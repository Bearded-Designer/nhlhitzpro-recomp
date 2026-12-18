"""Windows entry point. A private loopback picker validates matchup IDs and depth charts."""
import argparse
import json
import os
from pathlib import Path
import secrets
import subprocess
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from eras import DEFAULT, plan
from rink import CODES, read_map, assignments
from profiles import LineBook, LIMIT
from eras_game import Game, HERE, session_lock
from install import DEFAULT as ORIGINAL, EXE, packs

def page(league,preview=False,profiles=None,fx=None):
    profiles=profiles or LineBook(league,None)
    mappings={} if preview else read_map(HERE.parent/'rink_map.json')
    counts={host:len(assignments(mappings,host)) for host in CODES}
    data=json.dumps(dict(fx=fx,season=league.season,rated=league.rated,teams=league.teams_list,preview=preview,initial=profiles.book["match"],mapped=counts,book=profiles.book,rev=profiles.revision),separators=(',',':')).replace('<','\\u003c')
    html=(HERE/'picker.html').read_text(encoding='utf-8')
    html=html.replace('/*LINE_CSS*/',(HERE/'line_editor.css').read_text(encoding='utf-8'))
    html=html.replace('/*LINE_JS*/',(HERE/'line_editor.js').read_text(encoding='utf-8'))
    html=html.replace('/*STAT_JS*/',(HERE/'stats.js').read_text(encoding='utf-8'))
    return html.replace('/*CATALOG*/null',data).encode('utf-8')

class Room:
    def __init__(self, game):
        self.game=game
        self.lock=threading.RLock()
        self.last=time.monotonic()
        self.status=dict(phase='ready',choices=DEFAULT,message='')
        self.profiles=getattr(game,'profiles',None) or LineBook(game.league,None)
        self.fx=game.effects if getattr(game,'binary',None) and game.binary.name!=EXE else None
        self.content=page(game.league,False,self.profiles,self.fx)
        self.path='/'+secrets.token_urlsafe(24)+'/'
        self.closing=False

    def report(self,phase,choices,message=''):
        with self.lock:
            self.status=dict(phase=phase,choices=choices,message=message)
            self.last=time.monotonic()

    def busy(self):
        return self.status['phase'] in ('preparing','playing')

    def run(self,choices):
        try:
            self.game.session(choices,self.report)
            self.report('ready',self.status['choices'])
        except Exception as exc:
            print('Game stopped.',str(exc),flush=True)
            self.report('error',self.status['choices'],str(exc))

    def save(self,data):
        if type(data) is not dict or set(data)!={'rev','book'}:
            raise ValueError('Invalid lineup request.')
        with self.lock:
            if self.busy() or self.closing:
                raise RuntimeError('Close the game before changing lines.')
            rev=self.profiles.save(data['book'],data['rev'])
            self.content=page(self.game.league,False,self.profiles,self.fx)
            self.last=time.monotonic()
            return {'rev':rev}

    def launch(self,selection):
        revision=None
        effects=self.fx
        if type(selection) is dict and 'fx' in selection:
            effects=selection.pop('fx')
            if not self.fx or effects not in ('lights','crowd','both','off'):
                raise ValueError('Invalid arena setting.')
        if type(selection) is dict and set(selection)=={'rev','match'}:
            revision=selection['rev']
            selection=selection['match']
        if not isinstance(selection,list) or len(selection)!=3 or not all(isinstance(k,str) for k in selection):
            raise ValueError('Invalid matchup.')
        plan(*selection)
        with self.lock:
            if self.busy() or self.closing:
                raise RuntimeError('Close the current game before switching rosters.')
            if revision is not None:
                self.profiles.check(revision)
            if effects:
                self.game.effects=effects
                self.fx=effects
                self.content=page(self.game.league,False,self.profiles,self.fx)
            self.report('preparing',selection)
            threading.Thread(target=self.run,args=(tuple(selection),),daemon=False).start()

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass
    def setup(self):
        super().setup()
        self.connection.settimeout(5)
    def reply(self,code,body,html=False):
        body=body if html else json.dumps(body).encode()
        self.send_response(code)
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',"default-src 'none'; connect-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.send_header('Content-Type',('text/html' if html else 'application/json')+'; charset=utf-8')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        room=self.server.room
        if self.headers.get('Host')!=self.server.host:
            return self.reply(403,{})
        if self.path==room.path:
            return self.reply(200,room.content,True)
        if self.path==room.path+'status':
            with room.lock:
                room.last=time.monotonic()
                status=room.status
            return self.reply(200,status)
        self.reply(404,{})

    def do_POST(self):
        room=self.server.room
        if (self.headers.get('Host')!=self.server.host or
            self.headers.get('Origin')!='http://'+self.server.host or
            self.headers.get('Content-Type')!='application/json' or
            self.path not in (room.path+'play',room.path+'quit',room.path+'lines')):
            return self.reply(403,{})
        try:
            n=int(self.headers.get('Content-Length','0'))
            if n<2 or n>(LIMIT+512 if self.path==room.path+'lines' else 220):
                raise ValueError('Invalid request.')
            data=json.loads(self.rfile.read(n))
            if self.path==room.path+'lines':
                return self.reply(200,room.save(data))
            if self.path==room.path+'quit':
                with room.lock:
                    if room.busy():
                        raise RuntimeError('Close the game first.')
                    room.closing=True
            else:
                room.launch(data)
            self.reply(200,room.status)
        except (ValueError,RuntimeError,OSError,RecursionError) as e:
            self.reply(400,{'message':str(e)})

def server(game):
    s=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    s.host='127.0.0.1:%d'%s.server_port
    s.room=Room(game)
    s.timeout=.5
    return s

def start(game):
    with server(game) as s:
        url='http://'+s.host+s.room.path
        print('Keep this window open. Open this local link if your browser did not start.\n'+url,flush=True)
        if os.name=='nt':
            try:
                os.startfile(url)
            except OSError:
                pass
        else:
            webbrowser.open(url)
        while not s.room.closing:
            s.handle_request()
            with s.room.lock:
                if not s.room.busy() and time.monotonic()-s.room.last>120:
                    break

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--game',type=Path,default=ORIGINAL)
    p.add_argument('--skip-textures',action='store_true')
    p.add_argument('--native',action='store_true',help='Build the optional F1 tab on Windows and launch it.')
    p.add_argument('--capture',action='store_true',help='Save texture IDs and decoded BMPs locally. Requires --native.')
    p.add_argument('--stock-ratings',action='store_true')
    p.add_argument('--effects',choices=['both','lights','crowd','off'],default='both')
    p.add_argument('--stock-audio',action='store_true')
    p.add_argument('--match',nargs=2,metavar=('AWAY','HOME'))
    p.add_argument('--base',choices=['classic','modern'],default='classic')
    p.add_argument('--prepare-only',action='store_true')
    args=p.parse_args()
    if args.capture and not args.native:
        p.error('Use Eras-F1.cmd --capture with the included native patch.')
    if args.match:
        plan(*args.match,args.base)
    print('HITZ ERAS   /   OFFLINE EXHIBITION\nClose the game before preparing a matchup. Use the original game folder.')
    root=args.game
    if not (root/EXE).is_file():
        root=Path(input('Paste the folder containing '+EXE+' and press Enter: ').strip().strip('"'))
    if root.name.lower()=='game_files':
        root=root.parent
    root=root.resolve(strict=True)
    if not (root/EXE).is_file():
        raise ValueError('Game executable missing. Choose a clean Windows recomp installation.')
    with session_lock(root):
        game=Game(root,HERE/'Content',not args.stock_audio)
        game.effects=args.effects
        game.league.rated=not args.stock_ratings
        textures=not args.skip_textures
        if not game.ready and packs(root) and textures:
            textures=not input('Copy your installed textures too? A full pack needs about 5 GB extra. [Y/n] ').strip().lower().startswith('n')
        game.setup(textures)
        if args.native:
            from build_f1 import build
            game.binary=build(game)
            game.capture=args.capture
        if args.match or args.prepare_only:
            choices=(*args.match,args.base) if args.match else tuple(game.profiles.book['match'])
            if args.prepare_only:
                print('Active teams:',*game.apply(choices))
            else:
                game.session(choices,lambda phase,selected:print(phase,*selected))
        else:
            start(game)

if __name__=='__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('Picker closed.')
    except (OSError,ValueError,KeyError,RuntimeError,subprocess.CalledProcessError) as error:
        print('Eras stopped.',error)
        raise SystemExit(1)
