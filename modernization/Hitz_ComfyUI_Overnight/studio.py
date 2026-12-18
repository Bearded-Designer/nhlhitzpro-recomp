"""Private studio. Binds only to loopback. No remote audio calls or user-supplied file paths."""
import json,sys,os,threading,traceback,secrets,hmac,webbrowser,io,wave
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs
from voices import ROOT,PACKS,PLAYERS,EVENTS,SCENES,FACET,STYLES,Renderer,reference,approve,check,spec,GAME,as_json,offline
def make_server(engine):
    secret=secrets.token_urlsafe(30)
    pool=ThreadPoolExecutor(max_workers=1);gate=threading.Lock()
    page=(ROOT/'Studio.html').read_bytes().replace(b'__SESSION__',secret.encode())
    def catalog():
        return dict(packs=PACKS,players=PLAYERS,events=EVENTS,scenes=SCENES,styles=STYLES,voices=FACET,
                saved={p:[x.stem for x in (ROOT/'GamePacks'/p).glob('*.wav') if x.stem in GAME] for p in PACKS})
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def send(self,code,mime,payload,filename=None):
            self.send_response(code)
            self.send_header("Content-Type",mime);self.send_header("Content-Length",str(len(payload)))
            self.send_header("Cache-Control","no-store");self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("X-Frame-Options","DENY");self.send_header("Referrer-Policy","no-referrer")
            self.send_header("Cross-Origin-Resource-Policy","same-origin")
            self.send_header("Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'; font-src data:; media-src blob: 'self'; connect-src 'self'; script-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
            if filename:self.send_header('X-Take',filename)
            self.end_headers()
            try:self.wfile.write(payload)
            except (ConnectionResetError,BrokenPipeError):pass
        def fail(self,code,error):self.send(code,'text/plain; charset=utf-8',str(error).encode())
        def do_GET(self):
            if self.headers.get('Host')!=host:return self.fail(403,'Invalid host.')
            url=urlsplit(self.path);q=parse_qs(url.query)
            try:
                if self.path=='/':return self.send(200,'text/html; charset=utf-8',page)
                if self.path=='/catalog':return self.send(200,'application/json',as_json(catalog()))
                if url.path=='/reference':
                    return self.send(200,'audio/wav',reference(q['tag'][0])[0])
                if url.path=='/ready':
                    k=q['id'][0];pack=q['pack'][0]
                    check(pack in PACKS and k in GAME,'Unknown event.')
                    path=ROOT/'GamePacks'/pack/(k+'.wav')
                    if path.is_file() and not path.is_symlink():return self.send(200,'audio/wav',path.read_bytes())
                self.fail(404,'No saved take yet.')
            except (KeyError,ValueError,OSError) as e:self.fail(400,e)
        def do_POST(self):
            if (self.headers.get('Host')!=host or self.headers.get('Origin')!='http://'+host or
                not hmac.compare_digest(self.headers.get('X-Booth','').encode(),secret.encode()) or
                self.headers.get_content_type()!='application/json' or self.path not in ('/render','/save')):
                return self.fail(403,'Open the URL in the studio console.')
            if not gate.acquire(False):return self.fail(409,'A take is already being made.')
            try:
                size=int(self.headers.get('Content-Length','0'));check(0<size<14000,'Invalid message size.')
                vals=json.loads(self.rfile.read(size));check(isinstance(vals,dict),'Invalid message.')
                if self.path=='/render':
                    req=spec(vals['pack'],vals['id'],vals['lines'],vals['gap'],vals['slot'],vals['mode'])
                    key,b,meta=pool.submit(engine.render,req).result()
                    return self.send(200,'audio/wav',b,key)
                target=approve(vals['pack'],vals['id'],vals['key'],vals['start'],vals['end'])
                self.send(200,'application/json',as_json({'saved':target.name}))
            except (KeyError,ValueError,TypeError,OSError) as e:self.fail(400,e)
            except Exception as e:
                traceback.print_exc()
                self.fail(500,'Check the studio console. '+str(e)[:300])
            finally:gate.release()
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    host='127.0.0.1:%d'%server.server_port
    return server,'http://'+host+'/'
if __name__=='__main__':
    offline();s,url=make_server(Renderer());print('Open',url,'on this computer. Leave this window open. Ctrl+C exits.',flush=True)
    try:webbrowser.open(url)
    except Exception:pass
    try:s.serve_forever()
    except KeyboardInterrupt:pass
    finally:s.server_close()
