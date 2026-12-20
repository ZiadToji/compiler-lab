"""Local-only graphical interface. Usage: python -m compilerlab.webapp."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading
import webbrowser
from .pipeline import analyze, result_dict, MAX_SOURCE
from .grammar import grammar_text

WEB=Path(__file__).with_name('web')
ROOT=Path(__file__).resolve().parents[1]
MAX_REQUEST=MAX_SOURCE*6+1000
class Handler(BaseHTTPRequestHandler):
    def send_bytes(self,data,content_type,status=200):
        self.send_response(status)
        self.send_header('Content-Type',content_type)
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self'; script-src 'self'; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(data)
    def send_json(self,obj,status=200):
        self.send_bytes(json.dumps(obj,ensure_ascii=False).encode('utf-8'),'application/json; charset=utf-8',status)
    def do_GET(self):
        assets={'/':('index.html','text/html; charset=utf-8'),'/style.css':('style.css','text/css; charset=utf-8'),'/app.js':('app.js','text/javascript; charset=utf-8')}
        if self.path in assets:
            filename,mime=assets[self.path]
            self.send_bytes((WEB/filename).read_bytes(),mime)
        elif self.path=='/api/grammar':
            self.send_json({'grammar':grammar_text()})
        elif self.path=='/api/examples':
            cases=json.loads((ROOT/'tests/cases.json').read_text(encoding='utf-8'))
            self.send_json([{'id':c['id'],'name':c['file'],'phase':c['phase'],'source':(ROOT/'tests/inputs'/c['file']).read_text(encoding='utf-8')} for c in cases])
        else: self.send_json({'error':'Not found'},404)
    def do_POST(self):
        if self.path!='/api/analyze': self.send_json({'error':'Not found'},404); return
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=MAX_REQUEST: self.send_json({'error':'Invalid or oversized request'},413); return
            data=json.loads(self.rfile.read(size))
            source=data['source']; filename=data.get('filename','<editor>')
            if not isinstance(source,str) or not isinstance(filename,str): raise ValueError
        except (ValueError,KeyError,TypeError,UnicodeError):
            self.send_json({'error':'Expected JSON with source and optional filename strings'},400); return
        self.send_json(result_dict(analyze(source,filename[:200])))
    def log_message(self,format,*args):
        print('[compiler-lab] '+(format % args))

def main():
    p=argparse.ArgumentParser(description='Run Compiler Lab on localhost only')
    p.add_argument('--port',type=int,default=8765)
    p.add_argument('--no-browser',action='store_true')
    a=p.parse_args()
    try: server=ThreadingHTTPServer(('127.0.0.1',a.port),Handler)
    except OSError as e: p.error(f'Cannot start server: {e}')
    url=f'http://127.0.0.1:{server.server_port}/'
    print(f'Compiler Lab is available at {url}\nPress Ctrl+C to stop.')
    if not a.no_browser: threading.Timer(.5,lambda:webbrowser.open(url)).start()
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()

if __name__=='__main__': main()
