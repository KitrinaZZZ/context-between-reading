"""Start or reopen the local research tool. No inference runs on launch."""
import argparse,json,os,shutil,subprocess,sys,time,urllib.request,webbrowser
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def ready(port):
    try:
        with urllib.request.urlopen(f'http://127.0.0.1:{port}/api/status',timeout=1) as r:
            x=json.load(r);return x.get('local') is True and x.get('patch_protocol')=='context-patch-v1'
    except Exception:return False

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=4188);parser.add_argument('--no-browser',action='store_true');args=parser.parse_args()
    url=f'http://127.0.0.1:{args.port}/canvas.html'
    if not ready(args.port):
        if not (ROOT/'site/dist/canvas.html').exists():
            subprocess.run([sys.executable,str(ROOT/'scripts/build_context_canvas.py')],check=True)
            runtime=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies'
            pnpm=shutil.which('pnpm') or str(runtime/'bin/fallback/pnpm')
            env=dict(os.environ);env['PATH']=str(runtime/'node/bin')+os.pathsep+env.get('PATH','')
            subprocess.run([pnpm,'run','build'],cwd=ROOT/'site',env=env,check=True)
        area=ROOT/'data/restricted/context-run-v1.4/canvas_service';area.mkdir(parents=True,exist_ok=True);area.chmod(0o700)
        with (area/'server.log').open('ab') as log:
            p=subprocess.Popen([sys.executable,str(ROOT/'scripts/serve_context_canvas.py'),'--port',str(args.port)],cwd=ROOT,stdout=log,stderr=log,start_new_session=True)
        (area/'server.pid').write_text(str(p.pid))
        for _ in range(40):
            if ready(args.port):break
            if p.poll() is not None:raise SystemExit('Research server could not start. Inspect '+str(area/'server.log'))
            time.sleep(.25)
        else:raise SystemExit('The local server has not become ready. Inspect '+str(area/'server.log'))
    print('Reading Between Contexts is running: '+url)
    print('No model request runs on opening. Formal study and new exploratory jobs remain separate.')
    if not args.no_browser:webbrowser.open(url)
if __name__=='__main__':main()
