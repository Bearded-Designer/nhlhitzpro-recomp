"""One-machine audio booth. The only writable endpoint accepts a short text read."""
from concurrent.futures import ThreadPoolExecutor
import argparse
import hmac
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json
import secrets
import threading
import traceback
import webbrowser
from engine import BASE, LocalVoice, validate_model, MODEL, IS_MAC, offline

def make_server(engine):
    secret=secrets.token_urlsafe(30)
    page=(BASE/"Voice_Booth.html").read_bytes().replace(b'__LOCAL_SESSION__',secret.encode())
    gate=threading.Lock()
    worker=ThreadPoolExecutor(max_workers=1,thread_name_prefix="tts")
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def send(self,code,typ,content,filename=None):
            self.send_response(code)
            self.send_header("Content-Type",typ)
            self.send_header("Content-Length",str(len(content)))
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("X-Frame-Options","DENY")
            self.send_header("Referrer-Policy","no-referrer")
            self.send_header("Cross-Origin-Resource-Policy","same-origin")
            if filename: self.send_header("X-Take",filename)
            self.end_headers()
            try:self.wfile.write(content)
            except (ConnectionResetError,BrokenPipeError):pass
        def fail(self,code,error):
            self.send(code,"text/plain; charset=utf-8",str(error).encode())
        def do_GET(self):
            if self.headers.get("Host")!=host:
                return self.fail(403,"Use the address printed in the booth console.")
            if self.path!="/":
                return self.fail(404,"No such file.")
            self.send(200,"text/html; charset=utf-8",page)
        def do_POST(self):
            if (self.path!="/render" or self.headers.get("Host")!=host or
                self.headers.get("Origin")!="http://"+host or
                not hmac.compare_digest(self.headers.get("X-Booth","").encode(),secret.encode()) or
                self.headers.get_content_type()!="application/json"):
                return self.fail(403,"Please reopen the booth from its console URL.")
            try:n=int(self.headers.get("Content-Length","0"))
            except ValueError:n=0
            if not 0<n<13000:
                return self.fail(400,"Invalid request length.")
            if not gate.acquire(False):
                return self.fail(409,"The model is making another take. Wait for it to finish.")
            try:
                data=json.loads(self.rfile.read(n))
                blob,name=worker.submit(engine.create,data).result()
                self.send(200,"audio/wav",blob,name)
            except ValueError as ex:self.fail(400,ex)
            except Exception as ex:
                traceback.print_exc()
                if "out of memory" in str(ex).lower():
                    self.fail(500,"Out of memory. Close other GPU apps or restart with --cpu on Windows.")
                else:self.fail(500,"Local render failed. Check the booth console. "+str(ex)[:240])
            finally:gate.release()
    server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
    host="127.0.0.1:%d"%server.server_port
    return server,"http://"+host+"/"

def main():
    pa=argparse.ArgumentParser()
    pa.add_argument("--cpu",action="store_true",help="Force the PyTorch CPU fallback")
    pa.add_argument("--no-browser",action="store_true")
    pa.add_argument("--check",action="store_true",help="Load the installed model and make one local test call")
    args=pa.parse_args()
    offline()
    if IS_MAC and args.cpu:pa.error("The Mac build uses MLX on Apple silicon.")
    validate_model(MODEL)
    eng=LocalVoice(args.cpu)
    if args.check:
        eng.create(dict(id="soundcheck",text="Draisaitl waits... McDavid is in alone! He scores!",
            speaker="Ryan",direction="Live hockey radio. Start quietly, accelerate, then shout the goal with joy.",slot="A"))
        return
    server,url=make_server(eng)
    print("HITZ ERAS   |   LOCAL VOICE BOOTH\nOpen",url,"\nLeave this window open. Ctrl+C stops the booth.\n",flush=True)
    if not args.no_browser:
        try:webbrowser.open(url)
        except Exception:print("Open the URL above in your browser.")
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=="__main__": main()
