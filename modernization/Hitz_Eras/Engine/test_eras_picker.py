"""Local protocol test. Runs without a browser, Windows, or any executable game."""
from pathlib import Path
import http.client
import json
import sys
import threading
from eras import DEFAULT, League
from play_eras import server

class Fixture:
    def __init__(self,source):
        self.league=League(source,source)
        self.effects='both'
        self.binary=Path('Test06.exe')
        self.entered=threading.Event()
        self.stop=threading.Event()
        self.choices=None
    def session(self,choices,report):
        self.choices=choices
        report('playing',choices)
        self.entered.set()
        self.stop.wait(4)

def test(source):
    game=Fixture(source)
    with server(game) as s:
        t=threading.Thread(target=s.serve_forever,daemon=True)
        t.start()
        try:
            def request(action=None,choices=DEFAULT,origin=True,expected=200):
                con=http.client.HTTPConnection('127.0.0.1',s.server_port,timeout=4)
                h={'Content-Type':'application/json'}
                if origin:h['Origin']='http://'+s.host
                if action in ('play','quit'):
                    con.request('POST',s.room.path+action,json.dumps(choices),h)
                else:
                    con.request('GET',s.room.path+(action or ''))
                result=con.getresponse()
                assert result.status==expected,(action,result.status)
                data=result.read()
                con.close()
                return json.loads(data) if action else data
            html=request()
            assert b'"preview":false' in html and b'Connor' in html and b'Lemieux' in html
            assert b'/*CATALOG*/' not in html
            request('play',origin=False,expected=403)
            request('play',['M-EDM','M-EDM','classic'],expected=400)
            request('play',['M-EXP','C-PIT','classic'],expected=400)
            request('play',['M-NSH','C-PIT','unrecognized'],expected=400)
            assert request('status')['phase']=='ready'
            request('play',{'match':DEFAULT,'fx':'invalid'},expected=400)
            request('play',{'match':DEFAULT,'rev':s.room.profiles.revision,'fx':'crowd'})
            assert game.effects=='crowd'
            assert game.entered.wait(3) and game.choices==DEFAULT
            assert request('status')['phase']=='playing'
            request('play',expected=400)
            request('quit',expected=400)
            game.stop.set()
            for _ in range(50):
                if request('status')['phase']=='ready': break
            else: raise AssertionError('Session did not finish')
            request('quit')
            assert s.room.closing
        finally:
            game.stop.set()
            s.shutdown()
            t.join()
    print('Local picker service, roster page generation, selection, launch lock and shutdown passed.')

if __name__=='__main__':test(Path(sys.argv[1]))
