"""Loopback-only research canvas. Formal responses are read-only.
Live jobs use the existing English exploratory adapter and separate ignored storage.
"""
import argparse, json, os, re, secrets, threading, time, uuid
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
import build_context_canvas as builder
import context_patch
PATCH_WORKERS=threading.Semaphore(2)
import factor_lab as lab
from exploratory_adapter import execute, visitor_contract, validate_runtime
JOBS={};LOCK=threading.Lock();TOKEN=secrets.token_urlsafe(24)

def make_packet(data):
    if not isinstance(data,dict) or set(data)-{'comment','title','reply','background'}:raise ValueError('Only comment, title, reply and background are accepted.')
    for key in ('comment','title','reply','background'):
        value=data.get(key,'')
        if not isinstance(value,str) or len(value)>4000:raise ValueError('Each input must be text of at most 4,000 characters.')
    if not data.get('comment','').strip():raise ValueError('Enter a comment before running.')
    flags={'title':bool(data.get('title','').strip()),'reply':bool(data.get('reply','').strip()),'event':bool(data.get('background','').strip())}
    record={'comment_text':data['comment'].strip(),'thread_title':data.get('title','').strip(),'quoted_visible_text':data.get('reply','').strip()}
    event=[{'id':'EVENT01','text':data['background'].strip()}] if flags['event'] else []
    payload=lab.build_input('EXPLORATORY',record,flags,event,visitor_contract());payload['instruction']=lab.INSTRUCTION.replace('in Chinese','in English')
    return {'model_input':payload,'input_sha256':lab.source.digest(payload)}

def start_job(data):
    packet=make_packet(data);validate_runtime()
    with LOCK:
        if any(j['status']=='running' for j in JOBS.values()):raise ValueError('Another exploratory run is still running. Wait for it to finish.')
        key=uuid.uuid4().hex;area=lab.PRIVATE/'canvas_exploratory'/key
        lab.write(area/'input.json',{'scope':'exploratory_not_formal',**packet},True)
        JOBS[key]={'id':key,'status':'running','started':time.time(),'input':packet['model_input']}
    def work():
        try:
            row=execute(packet,area)
            with LOCK:JOBS[key].update(status='completed' if row['execution_status']=='completed' else 'failed',result=row,seconds=round(time.time()-JOBS[key]['started'],1))
        except Exception as exc:
            with LOCK:JOBS[key].update(status='failed',error=type(exc).__name__+': '+str(exc)[:180])
    threading.Thread(target=work,daemon=True).start();return {'id':key,'status':'running','scope':'exploratory_not_formal'}

def start_patch_job(data):
    packet=context_patch.make_packet(data)
    with LOCK:
        if sum(j['status'] in ('queued','running') for j in JOBS.values())>=8:raise ValueError('Eight runs are already queued.')
        key=uuid.uuid4().hex;area=lab.PRIVATE/'patch_exploratory'/key
        JOBS[key]={'id':key,'status':'queued','started':time.time(),'scope':'exploratory_not_formal','branch_id':packet['branch_id'],'client_revision':packet['client_revision']}
    def work():
        with PATCH_WORKERS:
            with LOCK:JOBS[key]['status']='running'
            try:
                row=context_patch.execute(packet,area)
                with LOCK:JOBS[key].update(status='completed' if row['execution_status']=='completed' else 'failed',result=row,seconds=round(time.time()-JOBS[key]['started'],1))
            except Exception as exc:
                with LOCK:JOBS[key].update(status='failed',error=type(exc).__name__+': '+str(exc)[:180])
    threading.Thread(target=work,daemon=True).start()
    return {'id':key,'status':'queued','scope':'exploratory_not_formal','client_revision':packet['client_revision']}

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs):super().__init__(*args,directory=str(lab.ROOT/'site/dist'),**kwargs)
    def allowed(self):
        host=self.headers.get('Host','');origin=self.headers.get('Origin')
        return host in (f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}') and (not origin or origin in (f'http://127.0.0.1:{self.server.server_port}',f'http://localhost:{self.server.server_port}','http://127.0.0.1:4173','http://localhost:4173'))
    def send_json(self,value,status=200):
        body=json.dumps(value,ensure_ascii=False).encode();self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
    def do_GET(self):
        if not self.allowed():self.send_json({'error':'Use the local research address.'},403);return
        route=urlparse(self.path).path
        if route=='/api/study':
            bundle=lab.PRIVATE/'canvas_bundle.json'
            self.send_json(lab.load(bundle) if bundle.exists() else self.server.study);return
        if route=='/api/status':
            try:cmd,_=lab.command();runner=Path(cmd[0]).is_file()
            except Exception:runner=False
            self.send_json({'local':True,'runner_detected':runner,'csrf_token':TOKEN,'patch_protocol':context_patch.PROTOCOL,'formal_jobs':0,'live_scope':'exploratory_not_formal'});return
        if route.startswith('/api/jobs/'):
            key=route.rsplit('/',1)[-1]
            with LOCK:row=JOBS.get(key)
            self.send_json(row or {'error':'Exploratory run not found.'},200 if row else 404);return
        if route.startswith('/api/'):
            self.send_json({'error':'Unknown research endpoint.'},404);return
        if route=='/':self.path='/canvas.html'
        super().do_GET()
    def do_POST(self):
        if not self.allowed() or self.headers.get('X-Research-Token')!=TOKEN:self.send_json({'error':'Open the local tool and retry.'},403);return
        if urlparse(self.path).path not in ('/api/run','/api/patch/run'):self.send_json({'error':'Unknown research endpoint.'},404);return
        try:
            length=int(self.headers.get('Content-Length','0'))
            limit=131072 if urlparse(self.path).path=='/api/patch/run' else 20000
            if not 0<length<=limit:raise ValueError('Input packet exceeds the size limit.')
            body=json.loads(self.rfile.read(length))
            row=start_patch_job(body) if urlparse(self.path).path=='/api/patch/run' else start_job(body)
            self.send_json(row,202)
        except (ValueError,AssertionError) as exc:self.send_json({'error':str(exc)},400)
        except Exception as exc:self.send_json({'error':type(exc).__name__+': '+str(exc)[:180]},503)
    def log_message(self,fmt,*args):
        if '/api/jobs/' not in str(args):print(fmt%args,flush=True)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=4188);args=parser.parse_args()
    if not (lab.ROOT/'site/dist/canvas.html').exists():raise SystemExit('Build the canvas first: cd site && pnpm run build')
    study=builder.build();server=ThreadingHTTPServer(('127.0.0.1',args.port),Handler);server.study=study
    print(f'Reading Between Contexts: http://127.0.0.1:{args.port}/canvas.html',flush=True)
    print('Local-only archive. Formal study unchanged. Ctrl+C stops this server.',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=='__main__':main()
