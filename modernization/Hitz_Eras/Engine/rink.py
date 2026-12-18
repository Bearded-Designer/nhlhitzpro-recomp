"""Apply precompiled rink graphics by slot, without overwriting an existing texture."""
import json, os, re, struct, tempfile, shutil, zlib
from contextlib import contextmanager
from pathlib import Path
from lineup import CODES, digest, readcsv, require
from install import is_link

VENUES = {v['code']:v for v in readcsv('arenas.csv')}
ROLES = dict(center=(1024,1024),boards=(2048,256),ribbon=(2048,256),
             venue=(1024,256),partner=(1024,256),expedia=(1024,256),doordash=(1024,256))
HERE=Path(__file__).resolve().parent
FOLDER='Eras04'
STAMP='eras04.json'
HEX=re.compile(r'[0-9A-Fa-f]{16}')
def place(v):
    return v['city']+', '+v['region']

def read_map(path):
    if not path.exists(): return {}
    obj=json.loads(path.read_text(encoding='utf-8-sig'))
    require(isinstance(obj,dict) and obj.get('format')==1 and isinstance(obj.get('entries'),list),
            'Expected format 1 rink_map.json.')
    data={}
    for row in obj['entries']:
        require(isinstance(row,dict) and isinstance(row.get('id'),str) and HEX.fullmatch(row['id'])
                and row.get('slot') in [*CODES,'*'] and isinstance(row.get('role'),str)
                and row['role'] in ROLES,'Check the rink texture ID, original slot and graphic role.')
        scope=data.setdefault(row['slot'],{})
        key=row['id'].upper()
        require(key not in scope,'Duplicate texture assignment for '+row['slot']+' '+key)
        scope[key]=row['role']
    return data

def assignments(mapping,host):
    return {**mapping.get('*',{}),**mapping.get(host,{})}

def check_dds(d,role):
    w,h=ROLES[role]
    require(len(d)>=128 and d[:4]==b'DDS ' and struct.unpack_from('<II',d,12)==(h,w)
            and struct.unpack_from('<I',d,28)[0]==max(w,h).bit_length()
            and struct.unpack_from('<8I',d,76)==(32,65,0,32,0xff0000,0xff00,255,0xff000000),
            'Invalid DDS for '+role)
    size=128
    for _ in range(max(w,h).bit_length()):
        size+=w*h*4
        w,h=max(w//2,1),max(h//2,1)
    require(len(d)==size,'Truncated texture '+role)
    return d

def graphic(folder,code,role):
    sub='Shared' if role in ('expedia','doordash') else code
    obj=zlib.decompressobj()
    data=obj.decompress((folder/sub/(role+'.dds.z')).read_bytes(),8*1024*1024)
    require(obj.eof and not obj.unused_data,'Invalid rink pack.')
    return check_dds(data,role)

def managed(folder):
    if not folder.exists():
        return False
    marker=folder/STAMP
    require(not is_link(folder) and marker.is_file() and not is_link(marker),'An unrelated Eras04 texture folder exists. Move it aside.')
    meta=json.loads(marker.read_bytes())
    require(isinstance(meta,dict) and meta.get('format')=='HitzEras04' and isinstance(meta.get('files'),dict)
            and {p.name for p in folder.iterdir()}=={STAMP,*meta['files']},'Modified Eras04 folder. Move it aside to keep your edits.')
    for name,sha in meta['files'].items():
        path=folder/name
        require(re.fullmatch('[0-9A-F]{16}_era_[a-z]+[.]dds',name) and not is_link(path) and path.is_file()
                and digest(path.read_bytes())==sha,'Eras04 texture modified. Move that folder aside to keep your edits.')
    return True

def other_ids(base,owned):
    # Avoid silently shadowing a user's hand-edited texture, even in a different category.
    for root,dirs,files in os.walk(base):
        p=Path(root)
        dirs[:]=[n for n in dirs if p/n!=owned and not n.startswith('.') and not is_link(p/n)]
        if len(p.relative_to(base).parts)>=3: dirs.clear()
        for name in files:
            if len(name)>20 and name[-4:].lower() in ('.png','.bmp','.dds') and HEX.fullmatch(name[:16]):
                yield name[:16].upper()

@contextmanager
def switch_rink(dest,home,host,engine=HERE):
    """One Eras process at a time. Undo texture changes if the table transaction fails."""
    require(host in CODES and (home in ['M-'+c for c in VENUES] or home=='C-'+host),'Bad home slot')
    base=dest/'data'/'texture_pack'
    parent=base/'rink'
    target=parent/FOLDER
    for folder in (dest/'data',base,parent,target):
        require(not folder.is_symlink() and (not folder.exists() or (folder.is_dir() and not is_link(folder))),
                'Unexpected texture folder link or file.')
    had=managed(target)
    code=home[2:]
    spec=assignments(read_map(engine.parent/'rink_map.json'),host) if home.startswith('M-') else {}
    if spec:
        collisions=set(other_ids(base,target))&spec.keys()
        require(not collisions,'A personal override already uses '+', '.join(sorted(collisions))+'. Remove the matching entry from rink_map.json.')
    if not spec and not had:
        yield 0
        return
    parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.eras04-',dir=dest/'data') as tmp:
        old,new=Path(tmp)/'old',Path(tmp)/'new'
        if spec:
            new.mkdir()
            files={}
            for ident,role in spec.items():
                buf=graphic(engine/'Rinks',code,role)
                name=ident+'_era_'+role+'.dds'
                (new/name).write_bytes(buf)
                files[name]=digest(buf)
            (new/STAMP).write_text(json.dumps(dict(format='HitzEras04',team=code,slot=host,files=files)),encoding='utf-8')
            managed(new)
        if had: os.replace(target,old)
        moved=False
        try:
            if spec:
                os.replace(new,target)
                moved=True
            yield len(spec)
        except BaseException:
            if moved: os.replace(target,new)
            if had: os.replace(old,target)
            raise
