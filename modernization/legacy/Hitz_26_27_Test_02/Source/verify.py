"""Integration checks on supplied USA tables, without launching the game."""
import configparser,csv,subprocess
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import shutil,struct,sys
import install
from lineup import digest,PAIRS
from speech import Speech,verify_wav

def read_call(stream,entry):
    pos,size,_=entry
    stream.seek(pos)
    data=stream.read(size)
    verify_wav(data)
    return data

def sample(out,stream,entry,pause):
    buf=read_call(stream,entry)
    frames=struct.unpack_from('<I',buf,48)[0]
    decoded=subprocess.run(['ffmpeg','-v','error','-i','pipe:','-ar','22050','-f','s16le','pipe:'],
                           input=buf,stdout=subprocess.PIPE,check=True).stdout
    assert len(decoded)>=frames*2>0
    out.write(decoded[:frames*2]+bytes(round(pause*22050)*2))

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
            for profile,sound in [('-'.join(pair),True) for pair in PAIRS]+[('VGK-UTA',False)]:
                if profile=='SEA-VGK':
                    for rel in install.PACKS:
                        path=root/rel/'rink'
                        path.mkdir(parents=True)
                        (path/'1234567890fedcba_ice.dds').write_bytes(rel.encode())
                        (path/'ignore.log').write_bytes(b'skip')
                use_pack=profile!='WPG-SEA'
                folder=install.install(root,profile,content,sound,use_pack)
                assert folder.name=='Hitz 26-27 Test 02 '+profile+('' if sound else ' Rosters')
                for rel in install.PACKS:
                    base=folder/rel/'rink'
                    assert not (base/'ignore.log').exists()
                    if use_pack and (root/rel).exists():
                        img='1234567890fedcba_ice.dds'
                        assert (base/img).read_bytes()==rel.encode()
                        assert not (base/img).samefile(root/rel/'rink'/img)
                    else:assert not base.exists()
                dst=folder/'game_files'
                settings=configparser.ConfigParser()
                settings.read(folder/'data/settings.ini')
                for key,value in [('resolution_scale',5),('fullscreen',1),('aspect',4),('stretch',0),
                                  ('vsync',1),('frame_rate',60),('smaa',1),('anisotropy',16)]:
                    assert settings.getint('display',key)==value
                assert settings.getint('textures','enabled')==1
                assert not (dst/'UDATA').exists() and (root/'data/settings.ini').read_bytes()==b'old'
                assert (folder/'data'/'.moved-from-appdata').exists()
                try:
                    install.install(root,profile,content,sound)
                    raise AssertionError('Existing destination accepted')
                except FileExistsError:pass
                assert (dst/'FE'/'players.db').read_bytes()==(content/profile/'players.db').read_bytes()
                if not sound:
                    for path,h in expected['input'].items():
                        if path.startswith('Sound/'):install.check(dst/path,h)
                    continue
                bank=Speech((dst/'Sound/BaSpeech.hdr').read_bytes())
                arena=Speech((dst/'Sound/announcer.hdr').read_bytes())
                players=(dst/'FE/players.db').read_bytes()
                pdata={struct.unpack_from('<I',players,i)[0]:players[i:i+140] for i in range(0,len(players),140)}
                ids=list(struct.iter_unpack('<40H',(dst/'FE/rosters.db').read_bytes()))
                with (dst/'Sound/BaSpeech.dat').open('rb') as data, (dst/'Sound/announcer.dat').open('rb') as pa:
                    for i,slot in enumerate(ids[:30]):
                        for k in slot[:23]:
                            for _,_,table in bank.groups[:13]:
                                read_call(data,table[k])
                            goal=read_call(pa,arena.groups[5][2][k])
                            normal=read_call(pa,arena.groups[6][2][k])
                            assert normal!=goal
                    for k in (0,1,22):
                        for _,_,table in bank.groups[13:]:read_call(data,table[k])
                        for _,_,table in arena.groups[:5]:read_call(pa,table[k])
                    if profile=='SEA-VGK':
                        # Decode the preview from the installed copy, including a new arena goal announcement.
                        with (content.parent/'preview.raw').open('wb') as out:
                            for t,number,group,gap in [(11,97,8,.25),(23,87,4,.3),(2,88,11,.35),(1,None,13,.60)]:
                                k=t if number is None else next(j for j in ids[t][:23] if pdata[j][44]==number)
                                sample(out,data,bank.groups[group][2][k],gap)
                            for t,number,group,gap in [(1,None,0,.09),(1,10,5,.48),(11,97,6,.12)]:
                                k=t if number is None else next(j for j in ids[t][:23] if pdata[j][44]==number)
                                sample(out,pa,arena.groups[group][2][k],gap)
                shutil.rmtree(folder)
            bad=root/'bad.delta';bad.write_bytes(b'HNZ1'+struct.pack('<III',1,0,2048)+b'x')
            target=root/'target';target.write_bytes(bytes(2048))
            try:install.delta(target,bad);raise AssertionError('Truncated patch accepted')
            except ValueError:pass
            assert target.read_bytes()==bytes(2048)
            (game/'FE/players.db').write_bytes(b'wrong')
            try:install.install(root,'WPG-SEA',content);raise AssertionError('Mismatched roster accepted')
            except ValueError:pass
            shutil.copyfile(source/'players.db',game/'FE/players.db')
            assert not (root.parent/'Hitz 26-27 Test 02 WPG-SEA').exists()
        for name,value in expected['input'].items():install.check(game/name,value)
        assert (game/'UDATA/save').read_bytes()==b'old'
    print('Verified six full profiles, video options, local texture copying, both banks, roster-only, original hashes, existing destinations, incompatible input, and truncated delta.')
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
