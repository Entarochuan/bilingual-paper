"""Test process reuse, per-request isolation and incremental final answers offline."""
import concurrent.futures
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'skills/bilingual-paper/scripts'))
import codex_server
import alignment


# Wait for two separate threads and then interleave their replies in reverse order.
FAKE = r'''
import json, sys
def send(**data):
    print(json.dumps(data),flush=True)

threads = {}
for line in sys.stdin:
    msg = json.loads(line)
    method = msg["method"]
    if method=="initialized":continue
    data=msg["params"]
    result={}
    if method=="thread/start":
        assert data["sandbox"]=="read-only" and data["ephemeral"] and data["approvalPolicy"]=="never"
        result=dict(thread=dict(id=str(msg["id"]),ephemeral=True),sandbox=dict(type="readOnly"),approvalPolicy="never")
    elif method=="turn/start":
        tid=data["threadId"]
        result=dict(turn=dict(id=tid))
        threads[tid]=data["input"][0]["text"]
    send(id=msg["id"], result=result)
    if method=="turn/start" and len(threads)==2:
        for tid,text in reversed(list(threads.items())):
            common=dict(threadId=tid,turnId=tid)
            send(method="item/started",params=dict(common,item=dict(type="agentMessage",id="extra",phase="commentary")))
            send(method="item/agentMessage/delta",params=dict(common,itemId="extra",delta='{"answer":"skip me"}'))
            item=dict(type="agentMessage",id=tid,phase="final_answer")
            send(method="item/started",params=dict(common,item=item))
            content=json.dumps(dict(answer=text,zh="hidden draft",en=""))
            send(method="item/agentMessage/delta",params=dict(common,itemId=tid,delta=content))
            send(method="item/completed",params=dict(common,item=dict(item,text=content)))
        for tid in threads:
            send(method="turn/completed",params=dict(threadId=tid,turn=dict(id=tid,status="completed")))
        threads.clear()
'''


class ServerTest(unittest.TestCase):
    def test_incremental_answer(self):
        self.assertEqual(codex_server.preview('{"answer":"测试'), '测试')
        self.assertEqual(codex_server.preview('{"answer":"split\\'), '')
        self.assertEqual(codex_server.preview('{"answer":"\\ud83d'), '')
        self.assertEqual(codex_server.preview('{"answer":"\\ud83d\\udc2f"}'), '🐯')
        self.assertEqual(codex_server.preview('{"answer":"A\\nB","zh":"draft'), "A\nB")
        self.assertEqual(codex_server.preview('{"zh":"draft","answer":"text"}'), '')

    def test_reuse_concurrency_and_restart(self):
        popen=subprocess.Popen
        def launch(cmd, **options):
            self.assertIn("stdio://",cmd)
            return popen([sys.executable,"-u","-c",FAKE],**options)
        with patch.object(codex_server,'compatible',return_value=True), \
             patch.object(codex_server.shutil,'which',return_value='codex'), \
             patch.object(codex_server.subprocess,'Popen',side_effect=launch) as launches:
            server=codex_server.CodexServer()
            self.addCleanup(server.close)
            def ask(text):
                parts=[]
                answer=alignment.complete(text,('answer','zh','en'),
                    lambda phase,part='':parts.append(part) if part else None,server=server)
                self.assertEqual(answer['answer'],text)
                self.assertEqual(parts,[text])
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                list(pool.map(ask,['left','right','one','two']))
                self.assertEqual(launches.call_count,1)
                old=server.get()
                old.process.kill()
                old.process.wait(timeout=3)
                list(pool.map(ask,['after','restart']))
                self.assertEqual(launches.call_count,2)
                self.assertFalse(Path(old.tmp.name).exists())
            current=server.get()
            server.close()
            self.assertIsNotNone(current.process.poll())
            self.assertFalse(Path(current.tmp.name).exists())

    def test_no_replay_after_turn_started(self):
        with patch.object(alignment.shutil,'which',return_value='codex'), \
             patch.object(alignment,'run_codex') as fallback, \
             patch.object(codex_server.CodexServer,'get') as get:
            get.return_value.complete.side_effect=ValueError('interrupted')
            with self.assertRaises(ValueError):
                alignment.complete('message',('answer',),server=codex_server.CodexServer())
            fallback.assert_not_called()
