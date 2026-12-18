"""Title data and portable lineup tests. Runs on local files only."""
import copy, http.client, json, os, shutil, struct, sys, tempfile, threading, time, zipfile
from pathlib import Path
from unittest.mock import patch
from eras import League, KEYS, DEFAULT, EXIT_TAG, plan
from eras_game import Game,replace_set
from lineup import digest
from play_eras import server
from profiles import TABLES, SIX, ORDER, LineBook, LineGuard, build_lines, initial, validate, selected, family, encode, LIMIT
from test_eras_picker import Fixture

def rotated(t):
    perm=ORDER.copy()
    for r in 'FDG':
        ix=[i for i,x in enumerate(t['people']) if family(x[3])==r]
        for i,p in enumerate(ix):perm[p]=ix[(i-1)%len(ix)]
    return perm

def book_all(league):
    book=initial()
    for t in league.teams_list:
        book['teams'][t['id']]={'active':'2','slots':{str(j):{'name':'Setup '+str(j),'order':rotated(t)} for j in range(1,4)}}
    return validate(book,league)

def failure(func):
    try:func()
    except (ValueError,OSError):return
    raise AssertionError('A malformed input was accepted')

def combinations(source):
    league=League(source,source)
    stock={k:(source/Path(k).name).read_bytes() for k in TABLES}
    book=book_all(league)
    assert len(encode(book))<=LIMIT
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/'Hitz_Lineups.json'
        rows=LineBook(league,f)
        rev=rows.save(book,'new')
        failure(lambda:rows.save(book,'new'))
        assert LineBook(league,f).book==book
        rows.save(initial(),rev)
        assert json.loads((f.parent/'Hitz_Lineups.previous.json').read_bytes())==book
        for seq in (ORDER[:-1],[0]*23,ORDER[:18]+[20,19,18]+ORDER[21:], [False]+ORDER[1:], [12]+ORDER[1:12]+[0]+ORDER[13:]):
            bad=initial();bad['teams']['M-ANA']['slots']['1']['order']=seq
            failure(lambda:validate(bad,league))
    for t in league.teams_list:
        k=t['id'];people=t['people']
        assert [family(p[3]) for p in people[:20]]==list('F'*12+'D'*6+'GG')
        assert len(set(rotated(t)))==23
    # Validate the full library once. In the exhaustive run use each pair alone for speed.
    count=0
    for a in KEYS:
        for h in KEYS:
            if a==h:continue
            pair=initial()
            pair['teams']={k:book['teams'][k] for k in (a,h)}
            for base in ('classic','modern'):
                choice=(a,h,base)
                active=plan(*choice)
                lines=build_lines(league,stock,active,choice,pair)
                changes={active.index(a),active.index(h)}
                for f,size in zip(TABLES,(38,12)):
                    assert len(lines[f])==len(stock[f])
                    assert lines[f][30*size:]==stock[f][30*size:]
                    for i in range(30):
                        if i not in changes:
                            assert lines[f][size*i:size*(i+1)]==stock[f][size*i:size*(i+1)]
                for key in [a,h]:
                    index=active.index(key)
                    first=struct.unpack_from('<6H',lines[TABLES[1]],index*12)
                    top=struct.unpack_from('<19H',lines[TABLES[0]],index*38)
                    orig=league.order[index]
                    assert set(top)<=set(orig) and len(set(top))==19
                    assert first==tuple(top[i] for i in SIX) and first[-1]==orig[19]
                    assert list(top)==[orig[j] for j in selected(book,key)['order'][:19]]
                count+=1
    assert count==7564
    print('Verified',count,'edited matchup configurations, 186 named presets and portable backups.',flush=True)

def real_launch(source,content):
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        root=tmp/'NHL Hitz Pro'
        stock=root/'game_files'
        for rel in ('FE','Sound'):(stock/rel).mkdir(parents=True)
        (stock/'default.xbe').write_bytes(b'test')
        (root/'nhl_hitz_pro_recomp.exe').write_bytes(b'stub')
        for n in json.loads((content/'media.json').read_bytes())['originals']:
            shutil.copyfile(source/n,stock/('FE' if n.endswith('.db') else 'Sound')/n)
        with patch('eras_game.XBE',digest(b'test')):
            game=Game(root,content)
            game.profiles=LineBook(game.league,tmp/'Hitz_Lineups.json')
            game.setup(False)
            choices=DEFAULT
            game.apply(choices)
            files=game.dest/'game_files'
            before={k:(files/k).read_bytes() for k in [*TABLES,*game.league.build(plan(*choices))]}
            book=initial()
            book['teams']['M-ANA']['active']='1'
            game.profiles.save(book,'new')
            def observe():
                x=struct.unpack_from('<6H',(files/TABLES[1]).read_bytes(),12)
                players=(files/'FE/players.db').read_bytes()
                numbers=[players[game.league.offsets[i]+44] for i in x]
                assert numbers==[91,61,77,2,50,33], numbers
                assert x==tuple(struct.unpack_from('<19H',(files/TABLES[0]).read_bytes(),38)[j] for j in SIX)
                assert all((files/key).read_bytes()==before[key] for key in before if key not in TABLES)
                return 0
            game.apply(choices)
            observe()
            # Verify that a new process accepts a previous --prepare-only session.
            assert Game(root,content).ready
            game.line_guard.restore(replace_set)
            assert all((files/k).read_bytes()==v for k,v in before.items())
            with patch('eras_game.subprocess.Popen') as proc:
                proc.return_value.wait.side_effect=observe
                game.session(choices,lambda *x:None)
                assert proc.call_count==1
            assert not game.line_guard.marker.exists()
            assert all((files/k).read_bytes()==v for k,v in before.items())
            original=os.replace
            def fail_after_first_table(s,d):
                if str(s).endswith('5.new'):raise OSError('blocked write')
                return original(s,d)
            with patch('eras_game.os.replace',side_effect=fail_after_first_table):
                failure(lambda:game.apply(choices))
            assert all((files/k).read_bytes()==v for k,v in before.items())
            game.line_guard.restore(replace_set)
            (files/TABLES[0]).write_bytes(b'x'*len(before[TABLES[0]]))
            failure(lambda:game.apply(choices))
            for f in TABLES:assert (stock/f).read_bytes()==before[f]
    print('Verified both Anaheim tables, player and audio identity, interrupted switch, original protection and recovery.',flush=True)

def endpoint(source):
    with tempfile.TemporaryDirectory() as tmp:
        game=Fixture(source)
        game.profiles=LineBook(game.league,Path(tmp)/'Hitz_Lineups.json')
        with server(game) as svc:
            th=threading.Thread(target=svc.serve_forever,daemon=True);th.start()
            def request(route,value,code=200):
                client=http.client.HTTPConnection('127.0.0.1',svc.server_port,timeout=5)
                client.request('POST',svc.room.path+route,json.dumps(value),{'Origin':'http://'+svc.host,'Content-Type':'application/json'})
                r=client.getresponse();payload=json.loads(r.read());client.close()
                assert r.status==code,payload
                return payload
            try:
                book=book_all(game.league)
                res=request('lines',dict(book=book,rev='new'))
                assert len(res['rev'])==64 and game.profiles.book==book and res['rev'].encode() in svc.room.content
                request('lines',dict(book=initial(),rev='new'),400)
                request('play',dict(match=list(DEFAULT),rev='new'),400)
                request('play',dict(match=list(DEFAULT),rev=res['rev']))
                assert game.entered.wait(3)
                request('lines',dict(book=initial(),rev=res['rev']),400)
            finally:
                game.stop.set();svc.shutdown();th.join()
    print('Saved via local picker. Stale requests and edits during play correctly rejected.',flush=True)

def art(content):
    from team_art import inspect_art
    from rink import graphic
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)/'game'
        for cat,id in [('logos','A'),('jerseys','B'),('rink','C')]:
            p=root/'texture_pack'/cat/(id*16+'_sample.dds')
            p.parent.mkdir(parents=True)
            p.write_bytes(graphic(content.parent/'Rinks','ANA','center'))
        name=inspect_art(root,Path(tmp),False)
        with zipfile.ZipFile(name) as z:
            assert len(z.read('team_art.csv').splitlines())==3 and b'C'*16 not in z.read('team_art.csv')
            assert all(not i.endswith(('.dds','.xbe','.xtp')) for i in z.namelist())
    print('Optional jersey / logo inventory was limited to the two test categories.')

if __name__=='__main__':
    source,content=map(Path,sys.argv[1:3])
    combinations(source);endpoint(source);real_launch(source,content);art(content)
