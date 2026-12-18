"""Exercise the real US tables and media without launching a proprietary title."""
import json
import os
import shutil
import struct
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from eras import (BANKS, CLASSIC_KEYS, DEFAULT, EXIT_TAG, KEYS, League, MODERN_KEYS,
                  decode_exit, env_value, plan, word)
from eras_game import Game, session_lock
from lineup import digest
from rink import VENUES,place
from speech import Speech, verify_wav

def check_layouts(source,content):
    media=json.loads((content/'media.json').read_bytes())
    league=League(source,source,media)
    for bank in BANKS:
        info=media[bank]
        extra=(content/(bank+'.extra')).read_bytes()
        assert len(extra)==info['length']-info['base']
        assert digest(extra)==info['extra']
        for name,(position,size) in info['index'].items():
            offset=position-info['base']
            assert offset>=0 and offset%2048==0 and offset+size<=len(extra)
            verify_wav(extra[offset:offset+size])
    assert len(league.teams_list)==62 and all(len(t['people'])==23 for t in league.teams_list)
    assert decode_exit(0) is None and decode_exit(0xC0000005) is None
    assert decode_exit(EXIT_TAG|63) is None and decode_exit(EXIT_TAG|65) is None
    unique=set()
    for ai,a in enumerate(KEYS):
        for bi,b in enumerate(KEYS):
            if a==b:
                try: plan(a,b,'classic')
                except ValueError: continue
                raise AssertionError('Duplicate side accepted')
            for mode,base in enumerate(('classic','modern')):
                code=EXIT_TAG | (mode<<12) | (ai<<6) | bi
                choice=(a,b,base)
                assert decode_exit(code)==choice
                assert env_value(*choice)==f'v1,{ai},{bi},{mode}'
                active=plan(*choice)
                assert len(set(active))==30 and {a,b}<=set(active)
                unique.add(active)
    print('Checked 3,782 ordered matchups on two league presets.',len(unique),'different active layouts.',flush=True)
    for index,active in enumerate(sorted(unique)):
        files=league.build(active)  # validates every new clip and every retained reference
        players=files['FE/players.db']
        teams=files['FE/teams.db']
        assert teams[30*216:]==league.teams[30*216:]
        for slot,key in enumerate(active):
            original=key in CLASSIC_KEYS
            if original:
                assert teams[slot*216:slot*216+216]==league.teams[slot*216:slot*216+216]
            else:
                v=VENUES[key[2:]]
                assert word(teams,slot*216+112,40)==v['venue']
                assert word(teams,slot*216+152,32)==place(v)
                assert word(teams,slot*216+68,40).endswith(" '27")
            club=league.teams_list[KEYS.index(key)]
            for i,k in enumerate(league.order[slot]):
                off=league.offsets[k]
                old=league.players[off:off+140]
                rec=players[off:off+140]
                assert rec[:4]==old[:4]
                if not original:
                    from ratings import SKATER,GOALIE
                    row06=league.season[key[2:]]['players'][i]
                    expected=old.copy()
                    for field,value in zip(GOALIE if row06['pos']=='G' else SKATER,row06['skills']):
                        expected[field]=value
                    assert rec[55:]==expected[55:]
                if original: assert rec==old
                row=club['people'][i]
                assert (rec[44],word(rec,21,17),word(rec,4,17))==tuple(row[:3])
        if index%200==0: print('Verified layout',index,flush=True)
    print('All layouts passed.',flush=True)

def check_install(source,content):
    with TemporaryDirectory() as tmp:
        root=Path(tmp)/'NHL Hitz Pro'
        base=root/'game_files'
        for rel in ['FE','Sound','UDATA']:
            (base/rel).mkdir(parents=True)
        (base/'UDATA/original.sav').write_bytes(b'test save')
        (root/'nhl_hitz_pro_recomp.exe').write_bytes(b'test placeholder')
        (base/'default.xbe').write_bytes(b'placeholder')
        for name in json.loads((content/'media.json').read_bytes())['originals']:
            shutil.copyfile(source/name,base/('FE' if name.endswith('.db') else 'Sound')/name)
        try: Game(root,content)
        except ValueError as e: assert 'default.xbe' in str(e)
        else: raise AssertionError('Unexpected executable accepted')
        with session_lock(root):
            try:
                with session_lock(root):
                    raise AssertionError('Lock collision missed')
            except ValueError: pass
        fake=digest(b'placeholder')
        with patch('eras_game.XBE',fake):
            wrong=root.parent/'Hitz Eras'
            wrong.mkdir()
            try: Game(root,content)
            except ValueError as e: assert 'different folder' in str(e)
            else: raise AssertionError('Unmanaged directory accepted')
            wrong.rmdir()
            game=Game(root,content)
            game.setup(False)
            target=game.dest/'game_files'
            assert not (target/'UDATA').exists()
            assert (game.dest/'data/settings.ini').read_bytes()==(Path(__file__).parent/'Graphics.ini').read_bytes()
            for bank in BANKS:
                with (target/'Sound'/(bank+'.dat')).open('rb') as f:
                    assert digest(f.read(game.media[bank]['base']))==digest((source/(bank+'.dat')).read_bytes())
                    assert digest(f.read())==game.media[bank]['extra']
            for choices in [DEFAULT,('M-PIT','C-PIT','classic'),('C-ATL','M-WPG','modern'),
                            ('M-SEA','M-VGK','modern'),('C-PHX','C-ATL','classic')]:
                active=game.apply(choices)
                assert active==plan(*choices)
            def installed():
                return {r:(target/r).read_bytes() for r in game.league.build(active)}
            before=installed()
            for rel,data in before.items():
                assert data==(source/Path(rel).name).read_bytes()
            original_replace=os.replace
            def blocked(src,dst):
                if str(src).endswith('2.new'): raise OSError('fixture interruption')
                original_replace(src,dst)
            with patch('eras_game.os.replace',side_effect=blocked):
                try: game.apply(DEFAULT)
                except OSError: pass
                else: raise AssertionError('Rollback not exercised')
            assert installed()==before
            # Simulate an F1 restart, followed by a normal exit.
            with patch('eras_game.subprocess.Popen') as proc:
                proc.return_value.wait.side_effect=[EXIT_TAG | 4096 | (KEYS.index('M-SEA')<<6) | KEYS.index('M-VGK'),0]
                changes=[]
                game.session(DEFAULT,lambda phase,choice:changes.append((phase,choice)))
                assert proc.call_count==2 and changes[-1]==('playing',('M-SEA','M-VGK','modern'))
                assert installed()==game.league.build(plan('M-SEA','M-VGK','modern'))
            assert Game(root,content).ready
            for rel,buf in before.items(): assert (base/rel).read_bytes()==buf
            assert (base/'UDATA/original.sav').read_bytes()==b'test save'
            stock=Game(root,content,False)
            stock.setup(False)
            stock.apply(DEFAULT)
            for b in BANKS:
                for ext in ['.hdr','.dat']:
                    rel='Sound/'+b+ext
                    assert digest((stock.dest/'game_files'/rel).read_bytes())==game.media['originals'][b+ext]
    print('US media, separate installation, stock fallback, F1 relay, classic reset, collision checks and rollback passed.')

if __name__=='__main__':
    source,content=map(Path,sys.argv[1:3])
    check_layouts(source,content)
    check_install(source,content)
