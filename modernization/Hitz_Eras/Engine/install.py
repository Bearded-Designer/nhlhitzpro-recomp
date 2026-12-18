"""Install a Hitz roster profile beside the user's game. Python 3.9+ standard library."""
from pathlib import Path
import argparse,hashlib,json,os,shutil,stat,struct,tempfile

BASE=Path(__file__).resolve().parent
DEFAULT=Path(r'C:\Games\NHL Hitz Pro')
EXE='nhl_hitz_pro_recomp.exe'
PROFILES=['WPG-UTA','SEA-VGK','WPG-SEA','WPG-VGK','SEA-UTA','VGK-UTA']
ROOT_FILES=[EXE,'SDL3.dll','config.exe','version.txt','shader_keys.txt']
XBE='42b7f3f3e7487320aeee1445281c673313b904fe290bc6d1e2a5b69dc57efb1d'

def check(path,expected):
    sha=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1<<20),b''):sha.update(chunk)
    if sha.hexdigest()!=expected:
        raise ValueError(f'Checksum mismatch for {path.name}. Use a clean USA install and extract the entire ZIP.')

def delta(path,patch):
    with path.open('r+b') as dst,patch.open('rb') as src:
        magic,count=struct.unpack('<4sI',src.read(8))
        if magic!=b'HNZ1' or not 1<=count<=20000:raise ValueError('Invalid patch header.')
        previous=0
        for _ in range(count):
            pos,size=struct.unpack('<II',src.read(8))
            if not (size>0 and pos>=previous and pos+size<=path.stat().st_size and pos%2048==size%2048==0):
                raise ValueError('Out-of-range patch data.')
            block=src.read(size)
            if len(block)!=size:raise ValueError('Incomplete patch.')
            dst.seek(pos);dst.write(block)
            previous=pos+size
        if src.read(1):raise ValueError('Unexpected patch data.')

PACKS=('texture_pack','data/texture_pack')
def is_link(path):
    return path.is_symlink() or bool(getattr(path.lstat(),'st_file_attributes',0)&stat.FILE_ATTRIBUTE_REPARSE_POINT)

def packs(root):
    return [d for d in PACKS if (root/d).is_dir() and not is_link(root/d)]

def video(root,staging,textures):
    shutil.copyfile(BASE/'Graphics.ini',staging/'data/settings.ini')
    print('Video preset: 5x, Auto, SMAA, 16x filtering, 60 fps.',flush=True)
    copied=0
    if textures:
        for rel in packs(root):
            print('Copying texture images from',root/rel,flush=True)
            def images(folder,names):
                omit=[]
                for name in names:
                    src=Path(folder)/name
                    if is_link(src) or (not src.is_dir() and src.suffix.lower() not in ('.dds','.png','.bmp')):
                        omit.append(name)
                return omit
            shutil.copytree(root/rel,staging/rel,copy_function=shutil.copyfile,ignore=images)
            copied+=sum(1 for p in (staging/rel).rglob('*') if p.is_file())
    if copied:print('Texture images copied:',copied)
    else:print('Using the original textures at higher render scale. The separate hi-res pack is optional.')

