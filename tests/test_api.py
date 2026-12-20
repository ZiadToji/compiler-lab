"""Standard-library HTTP integration tests: no browser dependencies."""
import json
from pathlib import Path
import sys
import threading
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from compilerlab.webapp import Handler

def main():
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}'
    def get(path):
        with urlopen(url+path) as r: return r.read()
    def post(data):
        request=Request(url+'/api/analyze',data=data,headers={'Content-Type':'application/json'})
        with urlopen(request) as r: return json.load(r)
    try:
        assert b'Compiler Lab' in get('/')
        assert b'.pipeline' in get('/style.css')
        assert b'async function run' in get('/app.js')
        examples=json.loads(get('/api/examples'))
        assert len(examples)==20
        assert 'P50' in json.loads(get('/api/grammar'))['grammar']
        for case in examples:
            r=post(json.dumps({'source':case['source'],'filename':case['name']}).encode())
            assert r['filename']==case['name'] and r['source']==case['source']
            if case['phase']=='valid': assert r['accepted'] and r['tac'] and r['derivation']
            else: assert not r['accepted'] and r[case['phase']]
        for invalid in (b'bad',b'[]',b'{"source":42}'):
            try: post(invalid)
            except HTTPError as e: assert e.code==400
            else: raise AssertionError('Malformed request accepted')
        print('PASS: All UI assets, grammar, 20 examples, all 20 analysis requests and 3 invalid JSON requests.')
    finally:
        server.shutdown();server.server_close()
if __name__=='__main__':main()
