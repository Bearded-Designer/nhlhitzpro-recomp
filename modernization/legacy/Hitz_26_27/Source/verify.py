"""Integration checks on supplied USA tables, without launching the game."""
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import shutil,struct,sys
import install
from lineup import digest,PAIRS
from speech import Speech,verify_wav

def run(source,content):
    expected=json.loads((content/'manifest.json').read_text())
    labels=list(csv.DictReader((content/'Rosters.csv').open(encoding='utf-8-sig')))
    assert len(labels)==736
    with TemporaryDirectory() as tmp:
        root=Path(tmp)/'NHL Hitz Pro'
        game=root/'game_files'
        for sub in ['FE','Sound','UDATA']:(game/sub).mkdir(parents=True)
        (root/install.EXE).write_bytes(b'test placeholder')
        (root/'data').mkdir()
        (root/'data'/'settings.ini').write_bytes(b'old')
        (game/'UDATA'/'save').write_bytes(b'old')
        (game/'default.xbe').write_bytes(b'non-executable test fixture')
        for name in expected['input']:
            shutil.copyfile(source/Path(name).name,game/name)
        try:
            install.install(root,'WPG-UTA',content)
            raise AssertionError('Wrong XBE accepted')
        except ValueError as e:assert 'default.xbe' in str(e)
        # Only replace the missing test XBE checksum. Keep all real table, clip and audio checks active.
        with patch.object(install,'XBE',digest((game/'default.xbe').read_bytes())):
            for profile,sound in [('WPG-UTA',True),('SEA-VGK',True),('VGK-UTA',False)]:
                folder=install.install(root,profile,content,sound)
                dst=folder/'game_files'
                assert not (folder/'data'/'settings.ini').exists() and not (dst/'UDATA').exists()
                assert (folder/'data'/'.moved-from-appdata').exists()
                try:
                    install.install(root,profile,content,sound)
                    raise AssertionError('Existing destination accepted')
                except FileExistsError:pass
                assert (dst/'FE'/'players.db').read_bytes()==(content/profile/'players.db').read_bytes()
                if not sound:
                    install.check(dst/'Sound/BaSpeech.dat',expected['input']['Sound/BaSpeech.dat'])
                    continue
                bank=Speech((dst/'Sound/BaSpeech.hdr').read_bytes())
                players=(dst/'FE/players.db').read_bytes()
                pdata={struct.unpack_from('<I',players,i)[0]:players[i:i+140] for i in range(0,len(players),140)}
                ids=list(struct.iter_unpack('<40H',(dst/'FE/rosters.db').read_bytes()))
                with (dst/'Sound/BaSpeech.dat').open('rb') as data:
                    for i,slot in enumerate(ids[:30]):
                        for k in slot[:23]:
                            for _,_,table in bank.groups[:13]:
                                pos,size,_=table[k]
                                data.seek(pos);verify_wav(data.read(size))
                    if profile=='SEA-VGK':
                        # Read the advertised preview directly from the test installation.
                        with (content.parent/'preview.raw').open('wb') as out:
                            for t,number,group in [(11,97,11),(23,87,4),(0,91,8),(2,88,2),(1,None,13),(22,None,13)]:
                                k=t if number is None else next(j for j in ids[t][:23] if pdata[j][44]==number)
                                pos,size,_=bank.groups[group][2][k]
                                data.seek(pos)
                                buf=data.read(size)
                                import subprocess
                                decoded=subprocess.run(['ffmpeg','-v','error','-i','pipe:','-ar','22050','-f','s16le','pipe:'],input=buf,stdout=subprocess.PIPE,check=True)
                                out.write(decoded.stdout+b'\x00'*11024)
            bad=root/'bad.delta';bad.write_bytes(b'HNZ1'+struct.pack('<III',1,0,2048)+b'x')
            target=root/'target';target.write_bytes(bytes(2048))
            try:install.delta(target,bad);raise AssertionError('Truncated patch accepted')
            except ValueError:pass
            assert target.read_bytes()==bytes(2048)
            (game/'FE/players.db').write_bytes(b'wrong')
            try:install.install(root,'WPG-SEA',content);raise AssertionError('Mismatched roster accepted')
            except ValueError:pass
            shutil.copyfile(source/'players.db',game/'FE/players.db')
            assert not (root.parent/'Hitz 26-27 WPG-SEA').exists()
        for name,value in expected['input'].items():install.check(game/name,value)
        assert (game/'UDATA/save').read_bytes()==b'old'
    print('Verified both full profiles, roster-only, original hashes, existing destinations, incompatible input, and truncated delta.')
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
