"""Local bilingual LaTeX proofreader. Python 3.10+."""
from pathlib import Path
import argparse, concurrent.futures, contextlib
import json, os, re, secrets, shutil, subprocess, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from collections import Counter

ASSETS = Path(__file__).resolve().parents[1] / "assets"
SUFFIXES = set(".tex .sty .cls .cfg .def .clo .bib .bst .bbl .png .jpg .jpeg .pdf .eps .svg .dat .tikz .pgf .csv .ttf .otf .ltx .bbx .cbx .lbx .fd .ist .bst .txt".split())
HEAD = re.compile(r"\\(?:chapter|(?:sub)*section|paragraph)\*?(?:\[[^]]*\])?\{([^{}]*)\}")
EDITABLE_HEAD = re.compile(r'^\s*\\(title|chapter|(?:sub)*section|paragraph)\*?\s*(?:\[[^\]\n]*\])?\s*\{((?:[^{}]|\{[^{}]*\})+)\}')
BLOCK = re.compile(r"\\(begin|end)\{([^}]+)\}")
REF = re.compile(r"\\(?:input|include)\s*\{([^}]+)\}")
TOKEN = re.compile(r"⟦([1-9][0-9]*)⟧")
ARG = r"(?:\[[^\[\]\n]*\]|\{(?:[^{}]|\{[^{}]*\})*\})"
TECH = re.compile(r"(?<!\\)\$(?:\\.|[^$\\])+\$|\\\(.*?\\\)|~?\\(?:[a-zA-Z@]+\*?(?:" + ARG + r")*|.)", re.S)
ENDINGS = re.compile(r"^(?:limitations?|ethic(?:s|al considerations)|acknowledg(?:e)?ments?|references|appendix|bibliography|局限性|参考文献|致谢|附录)$", re.I)
ESC = {ord(k):v for k,v in zip('&%$#_{}~^\\', [r'\&',r'\%',r'\$',r'\#',r'\_',r'\{',r'\}',r'\textasciitilde{}',r'\textasciicircum{}',r'\textbackslash{}'])}

def read(p):
    return json.loads(p.read_text(encoding='utf-8'))

def write(p, data):
    tmp = p.with_name(p.name + '.' + secrets.token_hex(5))
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    tmp.replace(p)

@contextlib.contextmanager
def locked(work):
    import fcntl
    with (work/'lock').open('a') as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        yield
        fcntl.flock(fh, fcntl.LOCK_UN)

def safe_copy(root, dst, main, work):
    for parent, dirs, files in os.walk(root, followlinks=False):
        d=Path(parent)
        dirs[:]=[x for x in dirs if not x.startswith('.') and x not in ('node_modules','__pycache__','build','dist','venv') and not (d/x).is_symlink() and (d/x).resolve()!=work]
        for name in files:
            p=d/name
            if name.startswith('.') or p.is_symlink() or p.suffix.lower() not in SUFFIXES or p==main.with_suffix('.pdf'):
                continue
            target=dst/p.relative_to(root)
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(p,target)

def scan(base, main, titles=None):
    if titles is None:titles=[]
    rows=[]; seen=set(); heading='Abstract'; heading_id=None; in_body=True
    def visit(p, root=False):
        nonlocal heading,heading_id,in_body
        p=p.resolve()
        if not p.is_relative_to(base) or p in seen or p.suffix!='.tex' or not p.is_file():
            return
        seen.add(p)
        lines=p.read_text(encoding='utf-8').splitlines(keepends=True)
        active=not root; depth=0; pending=[]
        def editable_heading(i):
            # Preserve the command, optional short form and any trailing label.
            raw=lines[i]
            for end in range(i+1,min(len(lines),i+16)+1):
                match=EDITABLE_HEAD.match(raw)
                if match:break
                if end==len(lines) or not lines[end].strip() or re.search(r'\\(?:begin|end|section|title)\b',lines[end]):
                    return
                raw+=lines[end]
            if not match:return
            body=match[2]
            if re.search(r'(?<!\\)%|[⟦⟧]',body):return
            tokens=[]
            def protect(m):
                tokens.append(m[0])
                return '⟦'+str(len(tokens))+'⟧'
            clean=TECH.sub(protect,body)
            if re.search(r'[{}$\\]',clean) or not re.search(r'[a-zA-Z\u4e00-\u9fff]',clean):
                return
            value=' '.join(clean.split())
            is_title=match[1]=='title'
            kind='title' if is_title else 'section'
            key=('t' if is_title else 'h')+str(1+sum(h['kind']==kind for h in titles))
            entry=dict(id=key,kind=kind,before=len(rows),heading='论文标题' if is_title else value,
                       file=p.relative_to(base).as_posix(),a=i,b=end,body=False,tokens=tokens,
                       prefix=raw[:match.start(2)],suffix=raw[match.end(2):],original=value,
                       en=value,zh='',initial_zh='',rev=0,need='zh')
            titles.append(entry)
            return entry
        def flush():
            if not pending:return
            a,b=pending[0],pending[-1]+1
            pending.clear()
            raw=''.join(lines[a:b]).strip()
            if not raw or '⟦' in raw or '⟧' in raw or re.search(r'(?<!\\)%|\\(?:input|include|begin|end|def|newcommand|label|item|caption|verb)\b',raw):
                return
            tokens=[]
            def stash(m):
                tokens.append(m[0])
                return '⟦'+str(len(tokens))+'⟧'
            clean=TECH.sub(stash,raw)
            if re.search(r'[{}$\\]|\\\[',clean) or not re.search(r'[a-zA-Z]{2,}',clean):
                return
            value=' '.join(clean.split())
            rows.append(dict(id='p'+str(len(rows)+1),heading=heading,heading_id=heading_id,file=p.relative_to(base).as_posix(),
                             a=a,b=b,body=in_body,tokens=tokens,original=value,en=value,zh='',rev=0,need='zh'))
        skip=0
        for i,line in enumerate(lines):
            if i<skip:continue
            t=line.strip()
            if not depth and re.match(r'\\title\s*[\[{]',t):
                flush()
                entry=editable_heading(i)
                if entry:skip=entry['b']
                continue
            if t.startswith(r'\begin{document}'):active=True; continue
            if not active:continue
            if t.startswith(r'\end{document}'):break
            if t.startswith('%') or not t:flush();continue
            if t.startswith(r'\begin{abstract}'):
                flush();heading='Abstract';heading_id=None;continue
            if t.startswith(r'\end{abstract}'):flush();continue
            env=BLOCK.findall(re.split(r'(?<!\\)%',t,1)[0])
            if depth or env:
                flush()
                for kind,_ in env:depth=max(0,depth+(1 if kind=='begin' else -1))
                continue
            if t.startswith((r'\appendix',r'\bibliography',r'\printbibliography')):
                flush();in_body=False;continue
            if re.match(r'\\(?:chapter|(?:sub)*section|paragraph)\*?\s*[\[{]',t):
                flush()
                entry=editable_heading(i)
                m=HEAD.match(t)
                heading_id=entry['id'] if entry else None
                if entry:
                    heading=entry['en'];skip=entry['b']
                elif m:heading=m[1]
                if ENDINGS.fullmatch(heading.strip()):in_body=False
                continue
            m=REF.fullmatch(t.split('%')[0].strip())
            if m:
                flush()
                child=Path(m[1])
                if not child.suffix:child=child.with_suffix('.tex')
                visit(base/child)
                continue
            if t.startswith(('\\[','\\]','$$',r'\label',r'\noindent\begin')) or (t.startswith('\\') and not t.startswith((r'\emph{',r'\text',r'\cite',r'\ref',r'\(',r'\noindent '))):
                flush();continue
            pending.append(i)
        flush()
    visit(base/main,True)
    if not rows:raise ValueError('请检查正文分段。普通段落用空行隔开，正文放在 document 环境内。')
    return rows

def init(work, main, engine, limit, demo):
    if work.exists() and any(work.iterdir()):raise ValueError('请为新稿选择空目录，已有稿件可直接运行 serve。')
    work.mkdir(mode=0o700,parents=True,exist_ok=True)
    base=work/'base'
    if demo:main=ASSETS/'example'/'main.tex'
    if not main:raise ValueError('请指定 --main 或选择 demo。')
    main=main.resolve()
    if not main.is_file() or main.suffix!='.tex' or work in main.parents:raise ValueError('请选择工作目录外的 LaTeX 主文件。')
    safe_copy(main.parent,base,main,work)
    titles=[]
    rows=scan(base,main.name,titles)
    if demo:
        pairs=read(main.parent/'pairs.json')
        for items,key in ((titles,'titles'),(rows,'paragraphs')):
            for r,translation in zip(items,pairs[key],strict=True):
                r.update(zh=translation,need='ok')
    for r in rows+titles:r['initial_zh']=r['zh']
    if engine=='auto':
        tex=(base/main.name).read_text(encoding='utf-8')
        engine='xelatex' if re.search(r'fontspec|xeCJK|ctex|xelatex',tex,re.I) else 'pdflatex'
    write(work/'draft.json',dict(version=1,main=main.name,engine=engine,limit=limit,rows=rows,titles=titles))
    print(f'{len(rows)} 段 · {engine} · v1')

def ordered(db):
    # Titles have their own IDs so paragraph links and previous drafts stay valid.
    titles=db.get('titles',[])
    names={t['id']:t['zh'] or t['en'] for t in titles if t['kind']=='section'}
    entries=list(db['rows'])
    for r in entries:
        if r.get('heading_id') in names:r['heading']=names[r['heading_id']]
    for t in reversed(titles):
        if t['id'] in names:t['heading']=names[t['id']]
        entries.insert(t['before'],t)
    return entries

def numbers(s):
    s=TOKEN.sub('',s.replace('％','%').replace('，',','))
    return Counter(re.findall(r'\d+(?:\.\d+)?%?',re.sub(r'(?<=\d),(?=\d{3}\b)','',s)))

def view(r):
    out={k:v for k,v in r.items() if k not in ['file','a','b','prefix','suffix','before']}
    out['check']=bool(r['zh'] and numbers(r['zh'])!=numbers(r['en']))
    return out

def validate_text(r,text):
    if not isinstance(text,str) or len(text)>50000 or any(ord(a)<32 and a not in '\n\r\t' for a in text):
        raise ValueError('请检查段落内容。')
    text=' '.join(text.split())
    if text and (sorted(map(int,TOKEN.findall(text)))!=list(range(1,len(r['tokens'])+1)) or re.search('[⟦⟧]',TOKEN.sub('',text))):
        raise ValueError(r['id']+' 请为每个公式和引用保留一个原编号。')
    return text

def apply(work, changes):
    if not isinstance(changes,list) or not changes:raise ValueError('请选择段落。')
    with locked(work):
        db=read(work/'draft.json')
        index={r['id']:r for r in ordered(db)}
        changed=[]
        for ch in changes:
            if not isinstance(ch,dict) or ch.get('id') not in index:raise ValueError('段落编号有误。')
            r=index[ch['id']]
            if ch.get('rev')!=r['rev']:raise ValueError(r['id']+' 有更新，请对照新版再保存。')
            old=dict(r);edited=[]
            for lang in ('zh','en'):
                if lang not in ch:continue
                text=validate_text(r,ch[lang])
                if text==r[lang]:continue
                if not text and lang=='en':raise ValueError('英文正文需要保留内容。')
                r[lang]=text;edited.append(lang)
            if edited:
                targets={'en' if l=='zh' else 'zh' for l in edited}
                if r['need']!='ok' and r['zh'] and old['zh']:targets.add(r['need'])
                r['need']='zh' if not r['zh'] else (next(iter(targets)) if len(targets)==1 else 'both')
            if edited and r['zh']==r['initial_zh'] and r['en']==r['original']:
                r['need']='ok' if r['zh'] else 'zh'
            if ch.get('sync') is True:
                if not r['zh']:raise ValueError('请先补全中文。')
                r['need']='ok'
            if old!=r:
                r['rev']+=1;changed.append(r['id'])
        if changed:
            ordered(db)
            db['version']+=1
            write(work/'draft.json',db)
        return dict(version=db['version'],rows=[view(index[x['id']]) for x in changes])

def render_text(r, lang):
    text=r[lang] or r['en']
    parts=TOKEN.split(text)
    return ''.join(r['tokens'][int(x)-1] if i%2 else x.translate(ESC) for i,x in enumerate(parts))

def project(work,db,lang,dst):
    shutil.copytree(work/'base',dst)
    byfile={}
    for r in ordered(db):byfile.setdefault(r['file'],[]).append(r)
    byfile.setdefault(db['main'],[])
    refs={}
    for f,rows in byfile.items():
        p=dst/f
        lines=p.read_text(encoding='utf-8').splitlines(keepends=True)
        if lang=='zh' and f==db['main'] and not re.search(r'\\(?:usepackage|documentclass)(?:\[[^]]*\])?\{[^}]*?(?:ctex|xeCJK)', ''.join(lines)):
            i=next(i for i,s in enumerate(lines) if r'\begin{document}' in s and not s.lstrip().startswith('%'))
            lines[i]=r'\usepackage[UTF8,scheme=plain,fontset=fandol]{ctex}'+'\n'+lines[i]
        for r in rows:
            i=r['a']
            if (lang=='zh' and r['zh']) or r['en']!=r['original']:
                replacement=r.get('prefix','')+render_text(r,lang)+r.get('suffix','\n')
                lines[i:r['b']]=[replacement]+['']*(r['b']-i-1)
        starts={r['a']:r['id'] for r in rows}
        n=1
        title=next((r['id'] for r in rows if r.get('kind')=='title'),None)
        for i,s in enumerate(lines):
            if i in starts:refs[starts[i]]=(f,n)
            if title and re.search(r'\\(?:maketitle|PaperTitle)\b',s.split('%')[0]) and title in refs:
                refs[title]=(f,n)
                title=None
            n+=s.count('\n')
        p.write_text(''.join(lines),encoding='utf-8')
    return refs


def run(cmd, cwd, timeout=90):
    p=subprocess.run(cmd,cwd=cwd,timeout=timeout,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                     text=True,encoding='utf-8',errors='replace')
    if p.returncode:
        (cwd/'proof-error.log').write_text(p.stdout,encoding='utf-8')
        raise ValueError('编译出错，请在工作目录查看 proof-error.log。')
    return p.stdout

def locate(root,pdf,refs,count):
    coords={}
    if not shutil.which('synctex'):return coords
    def get(item):
        key,(file,line)=item
        ans=subprocess.run(['synctex','view','-i',f'{line}:1:./{file}','-o',pdf.name],
                           cwd=root,capture_output=True,encoding='utf-8',errors='replace',timeout=12)
        m=re.search(r'Page:(\d+)\s+x:([-\d.]+)\s+y:([-\d.]+)',ans.stdout)
        if m and 1<=int(m[1])<=count:
            return key,(int(m[1]),float(m[2]),float(m[3]))
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
        for result in ex.map(get,refs.items()):
            if result:coords[result[0]]=result[1]
    return coords

def typeset(work,db,lang,tmp):
    root=tmp/lang
    refs=project(work,db,lang,root)
    main=Path(db['main'])
    pdf=root/main.with_suffix('.pdf')
    if not re.fullmatch(r'[\w][\w. -]*\.tex', main.name):
        raise ValueError('主文件名可用字母、数字、空格、点、下划线和短横线。')
    engine='xelatex' if lang=='zh' else db['engine']
    flags=['-interaction=nonstopmode','-halt-on-error','-file-line-error','-synctex=1','-no-shell-escape']
    try:
        if shutil.which('latexmk'):
            run(['latexmk','-norc','-xelatex' if engine=='xelatex' else '-pdf',*flags,main.name],root,180)
        else:
            cmd=[engine,*flags,main.name]
            run(cmd,root)
            aux=(root/main.with_suffix('.aux')).read_text(errors='replace')
            if (root/main.with_suffix('.bcf')).exists():run(['biber',main.stem],root)
            elif r'\bibdata' in aux:run(['bibtex',main.stem],root)
            run(cmd,root);run(cmd,root)
    except (ValueError,subprocess.TimeoutExpired) as err:
        log=root/'proof-error.log'
        if log.is_file():shutil.copyfile(log,work/(lang+'-proof-error.log'))
        raise ValueError(f'{lang} 编译未完成，查看 {lang}-proof-error.log。') from err
    info=run(['pdfinfo',pdf.name],root)
    total=int(re.search(r'Pages:\s*(\d+)',info)[1])
    sizes=run(['pdfinfo','-f','1','-l',str(total),pdf.name],root)
    dims={int(p):(float(w),float(h)) for p,w,h in re.findall(r'Page\s+(\d+) size:\s*([\d.]+) x ([\d.]+)',sizes)}
    raw=locate(root,pdf,refs,total)
    coord={k:[p,round(x/dims[p][0],5),round(y/dims[p][1],5)] for k,(p,x,y) in raw.items() if p in dims}
    last=[r['id'] for r in db['rows'] if r['body']]
    body=coord.get(last[-1],[None])[0] if last else None
    log=(root/main.with_suffix('.log')).read_text(errors='replace')
    text=run(['pdftotext','-layout',pdf.name,'-'],root)
    shutil.copyfile(pdf,tmp/(lang+'.pdf'))
    return {'pages':total,'body':body,'pos':coord,'overflow':len(re.findall(r'Overfull \\[hv]box',log)),
            'unresolved':bool(re.search('undefined (references|citations)|multiply defined',log,re.I) or '??' in text),
            'missing':log.count('Missing character:')}

def current(work):
    p=work/'current.json'
    return read(p) if p.exists() else {'version':0,'prev':0}

def build(work):
    db=read(work/'draft.json')
    version=db['version']
    prev=current(work)
    if version==prev['version']:return prev
    with tempfile.TemporaryDirectory(dir=work) as t:
        tmp=Path(t)
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(lambda l:typeset(work,db,l,tmp),['en','zh']))
        dest=tmp/'ready';dest.mkdir()
        meta={'version':version,'en':results[0],'zh':results[1]}
        for l in ['en','zh']:(tmp/(l+'.pdf')).rename(dest/(l+'.pdf'))
        write(dest/'draft.json',db)
        write(dest/'info.json',meta)
        with locked(work):
            prev=current(work)
            if prev['version']>=version:return prev
            if read(work/'draft.json')['version']!=version:return prev
            path=work/('v'+str(version))
            if not path.exists():dest.rename(path)
            write(work/'current.json',dict(version=version,prev=prev['version']))
            return current(work)

def serve(work,port,agent=False):
    prefix='/'+secrets.token_urlsafe(18)+'/'
    ui=(ASSETS/'index.html').read_bytes()
    status=dict(building=0,error='',failed=0)
    event=threading.Event()
    sync=None
    if agent:
        from alignment import Sync
        from codex_server import CodexServer
        def update(changes):
            result=apply(work,changes)
            event.set()
            return result
        sync=Sync(lambda:dict(rows=ordered(read(work/'draft.json'))),update,numbers,validate_text,CodexServer())
    def worker():
        while True:
            event.wait(1.2)
            if event.is_set():event.clear();time.sleep(.45)
            ver=read(work/'draft.json')['version']
            if ver in (current(work)['version'],status['failed']):continue
            status.update(building=ver,error='')
            try:
                build(work)
                status.update(failed=0,error='')
            except Exception as exc:
                e=str(exc) if isinstance(exc,ValueError) else '请检查本机编译环境和项目依赖。'
                print('v'+str(ver),str(exc),file=sys.stderr,flush=True)
                status.update(failed=ver,error=e)
            finally:status['building']=0
    def state():
        db=read(work/'draft.json')
        pub=current(work)
        out=dict(status,agent=bool(sync),models=sync.models if sync else {},
                 chats=sync.chat_status() if sync else {},jobs=sync.status() if sync else {},version=db['version'],limit=db['limit'],published=pub['version'],previous=pub['prev'],
                 rows=[view(r) for r in ordered(db)])
        for v in (pub['version'],pub['prev']):
            if v:out[str(v)]=read(work/f'v{v}'/'info.json')
        return out
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def reply(self,data,mime='application/json; charset=utf-8',code=200):
            if not isinstance(data,bytes):data=json.dumps(data,ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header('Content-Type',mime)
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Referrer-Policy','no-referrer')
            self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; object-src 'none'; base-uri 'none'; form-action 'none'")
            self.send_header('Content-Length',str(len(data)))
            self.end_headers()
            if self.command!='HEAD':self.wfile.write(data)
        def route(self):
            path=urlsplit(self.path).path
            return path[len(prefix):] if path.startswith(prefix) else None
        def do_HEAD(self):self.do_GET()
        def do_GET(self):
            key=self.route()
            if key in ('','index.html'):return self.reply(ui,'text/html; charset=utf-8')
            if key=='icon.svg':return self.reply((ASSETS/'icon.svg').read_bytes(),'image/svg+xml')
            if key=='state':return self.reply(state())
            if sync and re.fullmatch(r'chat/[pht][1-9][0-9]*',key or ''):
                thread=sync.conversation(key[5:])
                if thread['busy'] and urlsplit(self.path).query=='seq='+str(thread['seq']):
                    thread={k:v for k,v in thread.items() if k!='turns'}
                return self.reply(thread)
            m=re.fullmatch(r'v([1-9]\d{0,8})/(en|zh)(?:\.pdf|/(\d{1,5})\.png)',key or '')
            if m:
                v,lang,page=m.groups()
                root=work/('v'+v)
                if (root/'info.json').exists():
                    pdf=lang+'.pdf'
                    if not page:return self.reply((root/pdf).read_bytes(),'application/pdf')
                    if 0<int(page)<=read(root/'info.json')[lang]['pages']:
                        img=root/(lang+page+'.png')
                        if not img.exists():
                            png=subprocess.check_output(['pdftoppm','-png','-singlefile','-scale-to','1450','-f',page,'-l',page,pdf],cwd=root,timeout=25)
                            tmp=img.with_suffix('.'+secrets.token_hex(8))
                            tmp.write_bytes(png);tmp.replace(img)
                        return self.reply(img.read_bytes(),'image/png')
            self.reply({},code=404)
        def do_POST(self):
            if self.route() not in ('edit','retry','align','chat','clear-chat') or self.headers.get('X-Proof')!='1' or self.headers.get_content_type()!='application/json':
                return self.reply({},code=403)
            try:
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<=1000000:raise ValueError('请分批保存。')
                changes=json.loads(self.rfile.read(size))
                if self.route() in ('align','chat','clear-chat'):
                    if not sync:return self.reply({'error':'请用 --agent 启动服务。'},code=403)
                    if self.route()=='align':return self.reply(sync.start(changes),code=202)
                    return self.reply(sync.chat(changes,clear=self.route()=='clear-chat'),code=202)
                if self.route()=='retry':
                    status.update(failed=0,error='')
                    result={}
                else:result=apply(work,changes)
                event.set()
                self.reply(result)
            except (TypeError,KeyError,ValueError) as e:
                self.reply({'error':str(e)},code=409)
    with ThreadingHTTPServer(('127.0.0.1',port),Handler) as srv:
        print(f'http://127.0.0.1:{srv.server_port}{prefix}',flush=True)
        threading.Thread(target=worker,daemon=True).start()
        event.set()
        if sync:sync.server.warm()
        try:srv.serve_forever()
        finally:
            if sync:sync.server.close()

def main():
    os.umask(0o077)
    sys.dont_write_bytecode=True
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['demo','init','inspect','apply','build','serve','export'])
    p.add_argument('--work',type=Path,required=True)
    p.add_argument('--main',type=Path)
    p.add_argument('--limit',type=int,default=0)
    p.add_argument('--port',type=int,default=0)
    p.add_argument('--engine',choices=['pdflatex','xelatex','auto'],default='auto')
    p.add_argument('--lang',choices=['zh','en'],default='en')
    p.add_argument('--out',type=Path)
    p.add_argument('--agent',action='store_true',help='Enable paragraph chat and translation with Codex')
    p.add_argument('--pending',action='store_true')
    args=p.parse_args()
    w=args.work.resolve();action=args.action
    if action in ('init','demo'):
        return init(w,args.main,args.engine,args.limit,action=='demo')
    db=read(w/'draft.json')
    if action=='inspect':
        print(json.dumps([view(r) for r in ordered(db) if not args.pending or r['need']!='ok'],ensure_ascii=False,indent=2))
    if action=='apply':print(json.dumps(apply(w,json.load(sys.stdin)),ensure_ascii=False))
    if action=='build':
        cur=build(w)
        if cur['version']:print(json.dumps(read(w/('v'+str(cur['version']))/'info.json'),ensure_ascii=False))
    if action=='serve':serve(w,args.port,args.agent)
    if action=='export':
        if not args.out or args.out.exists() or w in args.out.resolve().parents:raise ValueError('请用 --out 指定工作目录外的新目录。')
        project(w,db,args.lang,args.out)
        print(f'v{db["version"]} · {args.lang} · {db["main"]}')
if __name__=='__main__':
    try:main()
    except KeyboardInterrupt:pass
    except (OSError,ValueError,subprocess.SubprocessError) as exc:
        print(str(exc),file=sys.stderr);sys.exit(1)
