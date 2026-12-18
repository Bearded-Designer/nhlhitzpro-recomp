"""Portable checks for statistics, staged speech cues and the native arena module."""
import json,sys,tempfile,subprocess,os
from pathlib import Path
from types import SimpleNamespace
from collections import Counter
from shutil import copyfile,copyfileobj
from eras import League,DEFAULT,BANKS,plan
from arena import cue_env

HERE=Path(__file__).resolve().parent
def run(source,tmp,compiled=None):
    media=json.loads((HERE/'Content/media.json').read_bytes())
    league=League(source,source,media)
    players=[p for t in league.season.values() for p in t['players']]
    assert len(players)==736 and sum(bool(p['now']) for p in players)==725
    assert len({p['id'] for p in players if p['id']})==734
    for p in players:
        assert 0<p['ovr']<=99 and all(0<x<=99 for x in p['skills'])
        now=p['now']
        if 'pts' in now:assert now['pts']==now['g']+now['a']
        if 'sa' in now:assert 0<=now['sv']<=now['sa'] and now['ga']>=0 and now['sec']>0
    for t in league.season.values():
        assert t['pts']==2*t['w']+t['ot']
    league.rated=False
    stock=league.tables(plan(*DEFAULT))[0]['FE/players.db']
    assert all(stock[o+55:o+140]==league.players[o+55:o+140] for o in league.offsets.values())
    league.rated=True
    game=SimpleNamespace(league=league,dest=tmp,effects='both')
    dest=tmp/'game_files'/'Sound';dest.mkdir(parents=True)
    for bank in BANKS:
        path=dest/(bank+'.dat')
        copyfile(source/path.name,path)
        with path.open('ab') as out,(HERE/'Content'/(bank+'.extra')).open('rb') as inp:
            copyfileobj(inp,out)
    for match,audio in [(DEFAULT,True),(('M-EDM','M-VAN','modern'),True),(('C-COL','C-ANA','classic'),True),(DEFAULT,False)]:
        tables=league.build(plan(*match),audio)
        for bank in BANKS:
            (dest/(bank+'.hdr')).write_bytes(tables['Sound/'+bank+'.hdr'])
        env=cue_env(game,match)
        cues=env['NHL_ERAS_CUES']
        kinds=Counter(cues[16::17])
        print(match,audio,kinds)
        assert len(cues)%17==0 and len(cues)<=768*17
        assert all(kinds[c]>0 for c in '12345')
        if compiled:
            with (tmp/'events.bin').open('wb') as f:
                for kind in '12345':
                    idx=cues[16::17].index(kind)*17
                    offset=int(cues[idx:idx+8],16)
                    f.write(offset.to_bytes(4,'little'))
                    with (dest/('announcer.dat' if int(kind)>3 else 'BaSpeech.dat')).open('rb') as inp:
                        inp.seek(offset);f.write(inp.read(128))
            subprocess.run([compiled],cwd=tmp,env={**os.environ,**env},check=True)
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td:
        run(Path(sys.argv[1]),Path(td),Path(sys.argv[2]).resolve() if len(sys.argv)>2 else None)
