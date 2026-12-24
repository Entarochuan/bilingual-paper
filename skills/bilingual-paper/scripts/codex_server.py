"""One stdio connection per editor, one ephemeral Codex thread per request."""
import itertools
import json
import os
from pathlib import Path
import queue
import re
import shutil
import subprocess
import tempfile
import threading
import time


def preview(raw):
    """Decode only the first answer string, even between JSON escape sequences."""
    match = re.match(r'^\s*\{\s*"answer"\s*:\s*(?=")', raw)
    if not match:
        return ''
    text = raw[match.end():]
    try:
        answer, _ = json.JSONDecoder().raw_decode(text)
    except json.JSONDecodeError:
        # A partial escape, including a split surrogate pair, can end a chunk.
        try:
            answer = json.loads(text + '"')
        except json.JSONDecodeError:
            return ''
    return '' if re.search('[\ud800-\udfff]', answer) else answer


def compatible():
    # app-server reads local settings. Keep the isolated exec path when a
    # custom provider, external server, or startup command is configured.
    home = Path(os.environ.get('CODEX_HOME') or Path.home()/'.codex')
    try:
        config = (home/'config.toml').read_text(encoding='utf-8')
    except FileNotFoundError:
        return True
    except (OSError, UnicodeError):
        return False
    return not re.search(r'\b(mcp_servers|model_providers?|notify|hooks|base_url|chatgpt_base_url)\b', config)


class Connection:
    def __init__(self, cli):
        self.tmp = tempfile.TemporaryDirectory(prefix='paper-codex-')
        self.lock = threading.Lock()
        self.writer = threading.Lock()
        self.ids = itertools.count(1)
        self.pending = {}
        self.streams = {}
        self.dead = False
        cmd = [cli, 'app-server', '--listen', 'stdio://', '-c', 'web_search="disabled"',
               '-c', 'model_reasoning_effort="low"']
        for feature in ('apps','plugins','shell_tool','unified_exec','multi_agent',
                        'multi_agent_v2','hooks','memories','image_generation'):
            cmd.extend(['--disable',feature])
        try:
            self.process = subprocess.Popen(cmd, cwd=self.tmp.name,
                env={**os.environ, 'CODEX_SQLITE_HOME':self.tmp.name},
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        except OSError:
            self.tmp.cleanup()
            raise
        threading.Thread(target=self.read, daemon=True).start()
        try:
            self.call('initialize', dict(clientInfo=dict(name='bilingual_paper',
                      title='Bilingual Paper', version='1.0')), 12)
            self.send(dict(method='initialized', params={}))
        except Exception:
            self.close()
            raise

    def send(self, message):
        with self.writer:
            self.process.stdin.write(json.dumps(message,ensure_ascii=False).encode()+b'\n')
            self.process.stdin.flush()

    def read(self):
        try:
            for line in self.process.stdout:
                msg = json.loads(line)
                if 'method' in msg and 'id' in msg:
                    # Never grant tools, permissions or other server requests.
                    self.send(dict(id=msg['id'],error=dict(code=-32601,message='Unsupported')))
                    continue
                with self.lock:
                    if 'id' in msg:
                        dest = self.pending.get(msg['id'])
                    elif msg.get('method') in ('item/started','item/agentMessage/delta',
                                              'item/completed','turn/completed'):
                        dest = self.streams.get(msg['params']['threadId'])
                    else:
                        continue
                    if dest is not None:
                        dest.put(msg)
        except (OSError,ValueError,KeyError,TypeError):
            pass
        finally:
            with self.lock:
                self.dead = True
                for dest in (*self.streams.values(), *self.pending.values()):
                    dest.put(None)

    def call(self, method, params, timeout=10):
        replies = queue.Queue()
        with self.lock:
            if self.dead:
                raise ConnectionError()
            key = next(self.ids)
            self.pending[key] = replies
        try:
            self.send(dict(method=method,params=params,id=key))
            reply = replies.get(timeout=timeout)
            if not reply or 'result' not in reply:
                raise ConnectionError()
            return reply['result']
        finally:
            with self.lock:
                self.pending.pop(key,None)

    def complete(self, prompt, schema, progress, model, effort):
        try:
            start = self.call('thread/start', dict(cwd=self.tmp.name,sandbox='read-only',
                approvalPolicy='never',ephemeral=True,model=model or None))
            tid = start['thread']['id']
        except (OSError,ValueError,KeyError,TypeError,queue.Empty):
            return None  # No prompt has been sent, so exec can take over.
        events = queue.Queue()
        try:
            if (not start['thread'].get('ephemeral') or start.get('sandbox',{}).get('type')!='readOnly'
                    or start.get('approvalPolicy')!='never'):
                return None
            with self.lock:
                self.streams[tid] = events
            if progress:
                progress('正在生成回复…')
            # From here on, a failed request must never be submitted twice.
            result = self.call('turn/start', dict(threadId=tid,effort=effort,
                input=[dict(type='text',text=prompt)],outputSchema=schema), timeout=30)
            turn = result['turn']['id']
            return collect(events,turn,progress)
        except queue.Empty:
            if 'turn' in locals():
                self.release('turn/interrupt', dict(threadId=tid,turnId=turn))
            raise ValueError('本次请求超时，请重试。') from None
        except (OSError,KeyError,TypeError,json.JSONDecodeError):
            raise ValueError('Codex 回复中断，请重试。') from None
        finally:
            with self.lock:
                self.streams.pop(tid,None)
            self.release('thread/unsubscribe', dict(threadId=tid))

    def release(self, method, params):
        try:
            self.send(dict(method=method,params=params,id=next(self.ids)))
        except (OSError,ValueError):
            pass

    def close(self):
        try:
            self.process.stdin.close()
        except OSError:
            pass
        try:
            self.process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()
        self.process.stdout.close()
        self.tmp.cleanup()


def collect(events, turn, progress):
    deadline = time.monotonic()+150
    message_id = final = None
    buffer = ''
    last = ''
    while True:
        event = events.get(timeout=max(0,deadline-time.monotonic()))
        if event is None:
            raise ConnectionError()
        method, params = event['method'], event['params']
        if method=='turn/completed':
            if params['turn']['id']!=turn:
                continue
            if params['turn']['status']!='completed' or not final:
                raise ValueError('Codex 未能完成回复，请检查模型和账号额度。')
            return json.loads(final)
        if params.get('turnId')!=turn:
            continue
        item = params.get('item',{})
        if item.get('type')=='agentMessage' and item.get('phase') in ('final_answer',None):
            if method=='item/started' and item.get('phase')=='final_answer':
                message_id = item['id']
            elif method=='item/completed':
                final = item['text']
        if (method=='item/agentMessage/delta' and message_id and params.get('itemId')==message_id
                and progress and len(buffer)<32000):
            buffer += params['delta']
            part = preview(buffer)
            if part and part!=last:
                progress('正在生成回复…',part)
                last = part


class CodexServer:
    def __init__(self):
        self.lock = threading.Lock()
        self.connection = None
        self.disabled = False

    def get(self):
        with self.lock:
            if self.disabled:
                return None
            if self.connection and (self.connection.dead or self.connection.process.poll() is not None):
                self.connection.close()
                self.connection = None
            if not self.connection:
                cli = shutil.which('codex')
                if not cli or not compatible():
                    self.disabled = True
                    return None
                try:
                    self.connection = Connection(cli)
                except (OSError,ValueError,queue.Empty):
                    self.disabled = True
                    return None
            return self.connection

    def warm(self):
        threading.Thread(target=self.get,daemon=True).start()

    def close(self):
        with self.lock:
            self.disabled = True
            if self.connection:
                self.connection.close()
                self.connection = None
