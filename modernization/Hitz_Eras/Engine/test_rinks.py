"""Exercise prebuilt graphics, the data switch and local discovery on isolated test files."""
from tempfile import TemporaryDirectory
from pathlib import Path
import sys,zipfile,json,struct,zlib
from eras import plan
from rink import VENUES,ROLES,switch_rink,read_map,assignments,graphic,CODES,digest,HERE,FOLDER
from scan_rinks import collect,inputs,STADIA,SIZES

def key(data):
    # Synthetic test values only. Production uses IDs from the local texture pack or capture.
    h,w=struct.unpack_from('<II',data,12)
    b=struct.pack('<II',w,h)+data[128:128+4*w*h]
    return '%08X%08X'%(zlib.crc32(b),zlib.adler32(b))

def run(art):
    assert len(VENUES)==32
    source={}
    for code in VENUES:
        for role in ROLES:
            d=graphic(art,code,role)
            k=key(d)
            source[code,role]=k
    assert len(set(source.values()))==162
    with TemporaryDirectory() as temp:
        out=Path(temp)
        eng=out/'Engine'
        eng.mkdir()
        import shutil
        shutil.copytree(art,eng/'Rinks')
        keys={r:source['ANA',r] for r in ROLES}
        file=out/'rink_map.json'
        entries=[dict(slot='*',id=keys[r],role=r) for r in ['center','ribbon','partner','boards']]
        entries.append(dict(slot='ATL',id=keys['partner'],role='venue'))
        def write(entries):
            file.write_text(json.dumps(dict(format=1,entries=entries)))
        for bad in [dict(slot='*',id='../image',role='center'),dict(slot='SEA',id=keys['center'],role='center'),
                    dict(slot='ATL',id=keys['center'],role='unknown'),entries[0]]:
            write(entries+[bad])
            try: read_map(file)
            except ValueError:continue
            raise AssertionError(bad)
        write(entries)
        dest=out/'Hitz Eras'
        folder=dest/'data'/'texture_pack'/'rink'/FOLDER
        (dest/'data').mkdir(parents=True)
        owned=dest/'texture_pack'/'rink'
        owned.mkdir(parents=True)
        old=owned/(keys['center']+'_vanilla.dds')
        orig=graphic(art,'ANA','center')
        old.write_bytes(orig)
        for home in ['M-'+c for c in VENUES]+['M-SEA','M-ANA','M-VGK']:
            away='C-ATL' if home=='M-SEA' else 'C-ANA'
            active=plan(away,home,'modern')
            host=CODES[active.index(home)]
            with switch_rink(dest,home,host,eng) as count:
                assert count==4
                for ident,r in assignments(read_map(file),host).items():
                    buf=(folder/(ident+'_era_'+r+'.dds')).read_bytes()
                    assert key(buf)==source[home[2:],r]
        assert old.read_bytes()==orig
        last={f.name:digest(f.read_bytes()) for f in folder.iterdir()}
        try:
            with switch_rink(dest,'M-UTA','ATL',eng):
                raise OSError('simulated table failure')
        except OSError as e: assert 'simulated' in str(e)
        assert {f.name:digest(f.read_bytes()) for f in folder.iterdir()}==last
        collision=folder.parent/(keys['center']+'_mine.dds')
        collision.write_bytes(orig)
        try:
            with switch_rink(dest,'M-SEA','ATL',eng):pass
        except ValueError as e:assert 'personal' in str(e)
        else: raise AssertionError('Would overwrite user art.')
        assert collision.read_bytes()==orig
        collision.unlink()
        stray=folder/'personal.txt'
        stray.write_text('retain')
        try:
            with switch_rink(dest,'C-ANA','ANA',eng):pass
        except ValueError as e:assert 'Modified' in str(e)
        else: raise AssertionError('Unsafe cleanup')
        assert stray.read_text()=='retain'
        stray.unlink()
        with switch_rink(dest,'C-ANA','ANA',eng) as count:assert not count and not folder.exists()
        assert old.read_bytes()==orig
        with switch_rink(dest,'M-SEA','ATL',eng) as count:assert count==4
        file.unlink()
        with switch_rink(dest,'M-SEA','ATL',eng) as count:assert not count and not folder.exists()
        assert list(inputs(dest))==[keys['center']]
        test=out/'NHL Hitz Pro'
        sta=test/'game_files'/'Stadium'
        sta.mkdir(parents=True)
        for slot,name in STADIA.items():
            with (sta/(name+'.xtp')).open('wb') as f: f.truncate(SIZES[slot])
        (sta/'f_park.xtp').write_bytes(b'test')
        (test/'game_files'/'default.xbe').write_bytes(b'must never ship')
        report,html=collect(test,out,False)
        with zipfile.ZipFile(report) as z:
            assert html is None and len(z.namelist())==32
            assert not any('f_park' in n or n.endswith('.xbe') for n in z.namelist())
        shutil.copytree(owned,test/'texture_pack'/'rink')
        other,html=collect(test,out,False)
        assert other!=report and html and keys['center'] in html.read_text(encoding='utf-8')
        with zipfile.ZipFile(other) as z:
            assert 'textures.csv' in z.namelist()
            if 'data:image/jpeg' in html.read_text(encoding='utf-8'):
                assert 'samples/'+keys['center']+'.jpg' in z.namelist() and not any('.xtp' in n for n in z.namelist())
    print('Passed 162 graphics, all teams, rotating slots, rollback, personal overrides, classic reset, scan and report.')
if __name__=='__main__':
    run(Path(sys.argv[1]) if len(sys.argv)>1 else HERE/'Rinks')
