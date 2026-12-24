"""GEO-Radar · localhost only. Run python app.py."""
from pathlib import Path
import json,secrets,threading,time,webbrowser,sys
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from providers import ENDPOINTS,validate,execute,request
from engine import QUESTIONS

ROOT=Path(__file__).resolve().parent
def read(f):return (ROOT/f).read_text(encoding='utf-8')
def serialize(obj):return json.dumps(obj,ensure_ascii=False,allow_nan=False,separators=(',',':'))
def export(data,lang):
    payload=serialize(data).replace('<',r'\u003c').replace('>',r'\u003e').replace('&',r'\u0026')
    return f"""<!doctype html><html lang="{lang}"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';script-src 'unsafe-inline';style-src 'unsafe-inline';img-src data:;base-uri 'none';form-action 'none'">
<title>GEO-Radar · {('品牌可见度报告' if lang=='zh' else 'AI visibility report')}</title>
<style>{read('style.css')}</style><body><div id="report"></div>
<script id="snapshot" type="application/json">{payload}</script>
<script>{read('report.js')}
Report.start(JSON.parse(document.getElementById('snapshot').textContent),'{lang}');</script></body></html>"""

def purge(s):
    for key,j in list(s.jobs.items()):
        if j.get('end') and j['end']<time.monotonic()-1800:del s.jobs[key]
def worker(s,job,cfg,providers):
    def update(progress):
        with s.lock:job['progress']=progress
    try:
        result=execute(cfg,providers,s.send,update)
        with s.lock:job.update(state='done',data=result,end=time.monotonic())
    except Exception:
        with s.lock:job.update(state='failed',end=time.monotonic())
    finally:
        for c in providers:c.clear()

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def reply(self,value,code=200,kind='application/json',download=None):
        body=(serialize(value) if kind=='application/json' else value).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type',kind+'; charset=utf-8')
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; form-action 'none'")
        if download:self.send_header('Content-Disposition','attachment; filename="'+download+'"')
        self.end_headers();self.wfile.write(body)
    def do_GET(self):
        s=self.server
        if self.headers.get('Host')!=s.host:return self.reply({},403)
        files={'/':('index.html','text/html'),'/style.css':('style.css','text/css'),
               '/console.js':('console.js','text/javascript'),'/report.js':('report.js','text/javascript')}
        if self.path in files:
            f,mime=files[self.path];return self.reply(read(f),kind=mime)
        if self.path=='/config':return self.reply(dict(questions=QUESTIONS,providers={k:v[0] for k,v in ENDPOINTS.items()}))
        path=self.path.split('/')
        if len(path) in (3,4) and path[1] in ('status','export'):
            with s.lock:
                purge(s);job=dict(s.jobs.get(path[2],{}))
            if not job:return self.reply({},404)
            if path[1]=='status':return self.reply(job)
            if len(path)==4 and path[3] in ('zh','en') and job['state']=='done' and job['data']['metrics']:
                return self.reply(export(job['data'],path[3]),kind='text/html',download='GEO-Radar-'+job['data']['cfg']['mode']+'-'+path[3]+'.html')
        self.reply({},404)
    def do_POST(self):
        s=self.server
        if self.headers.get('Host')!=s.host or self.headers.get('Origin')!='http://'+s.host or self.headers.get('X-GEO')!='local':
            return self.reply({},403)
        if self.path!='/start':return self.reply({},404)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 1<=n<=65000:raise ValueError()
            cfg,models=validate(json.loads(self.rfile.read(n)))
        except Exception:return self.reply({},400)
        with s.lock:
            purge(s)
            if any(v['state']=='running' for v in s.jobs.values()):return self.reply({},409)
            while len(s.jobs)>=8:s.jobs.pop(next(iter(s.jobs)))
            idx=secrets.token_hex(16)
            job=s.jobs[idx]={'state':'running'}
        threading.Thread(target=worker,args=(s,job,cfg,models),daemon=True).start()
        self.reply(dict(id=idx),202)

class Local(ThreadingHTTPServer):
    def handle_error(self,*args):pass

def server(send=request):
    s=Local(('127.0.0.1',0),Handler)
    s.host='127.0.0.1:'+str(s.server_port)
    s.lock=threading.Lock();s.jobs={};s.send=send
    return s

if __name__=='__main__':
    s=server();url='http://'+s.host
    print('GEO-Radar  '+url+'   Ctrl+C to stop',flush=True)
    try:
        if '--no-browser' not in sys.argv:webbrowser.open(url)
        s.serve_forever()
    except KeyboardInterrupt:pass
    finally:s.server_close()
