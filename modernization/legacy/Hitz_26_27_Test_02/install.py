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

def install(root,profile,content,voices=True,textures=True):
    if profile not in PROFILES:raise ValueError('Unknown profile')
    root=root.resolve(strict=True)
    source=root/'game_files'
    dest=root.parent/('Hitz 26-27 Test 02 '+profile+('' if voices else ' Rosters'))
    if dest.exists():raise FileExistsError(f'{dest} already exists. Nothing was replaced.')
    if not (root/EXE).is_file():raise FileNotFoundError(f'Cannot find {EXE} in {root}')
    m=json.loads((content/'manifest.json').read_text(encoding='utf-8'))
    print('Checking installation and patch...',flush=True)
    check(source/'default.xbe',XBE)
    banks=['BaSpeech','announcer'] if voices else []
    fe=['players.db','teams.db','rosters.db','lineups.db']
    original=['FE/'+f for f in fe+(['lines.db'] if voices else [])]+['Sound/'+b+x for b in banks for x in ('.dat','.hdr')]
    for rel in original:check(source/rel,m['input'][rel])
    for rel in [profile+'/'+f for f in fe[:2]]+[b+'.patch' for b in banks]+[profile+'/'+b+'.hdr' for b in banks]:
        check(content/rel,m['payload'][rel])
    print('Preparing a separate game folder. Your original files stay in place.',flush=True)
    staging=Path(tempfile.mkdtemp(prefix='.hitz-stage-',dir=root.parent))
    try:
        game=staging/'game_files'
        def skip(folder,files):
            return [n for n in files if n.lower() in ('udata','tdata','savedata','cache','titlecache')
                    or is_link(Path(folder)/n)]
        shutil.copytree(source,game,copy_function=shutil.copyfile,ignore=skip)
        for file in ROOT_FILES:
            if (root/file).is_file():shutil.copyfile(root/file,staging/file)
        if (root/'LICENSES').is_dir():shutil.copytree(root/'LICENSES',staging/'LICENSES')
        (staging/'data').mkdir()
        (staging/'data'/'.moved-from-appdata').touch()
        for f in fe[:2]:
            shutil.copyfile(content/profile/f,game/'FE'/f)
            check(game/'FE'/f,m['payload'][profile+'/'+f])
        for bank in banks:
            print('Applying and checking '+bank+'...',flush=True)
            target=game/'Sound'/(bank+'.dat')
            delta(target,content/(bank+'.patch'))
            check(target,m['output'][bank])
            hdr=bank+'.hdr'
            shutil.copyfile(content/profile/hdr,game/'Sound'/hdr)
            check(game/'Sound'/hdr,m['payload'][profile+'/'+hdr])
        video(root,staging,textures)
        if dest.exists():raise FileExistsError(str(dest))
        staging.rename(dest)
    except Exception:
        shutil.rmtree(staging,ignore_errors=True)
        raise
    return dest

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--game',type=Path,default=DEFAULT)
    parser.add_argument('--profile',choices=PROFILES)
    parser.add_argument('--rosters-only',action='store_true')
    parser.add_argument('--skip-textures',action='store_true')
    args=parser.parse_args()
    try:
        if not (args.game/EXE).is_file():
            args.game=Path(input('Paste the folder containing the game EXE: ').strip().strip('"'))
        if not args.profile:
            for i,profile in enumerate(PROFILES,1):print(i,profile)
            answer=input('Choose your two extra teams [1]: ').strip() or '1'
            if answer not in list('123456'):raise ValueError('Choose a number from 1 to 6.')
            args.profile=PROFILES[int(answer)-1]
            if not args.rosters_only:args.rosters_only=input('Include pre-rendered play-by-play and arena calls? [Y/n] ').strip().lower().startswith('n')
            if packs(args.game) and not args.skip_textures:
                args.skip_textures=input('Copy installed textures too? A full pack takes about 5 GB extra. [Y/n] ').strip().lower().startswith('n')
        folder=install(args.game,args.profile,BASE/'Content',not args.rosters_only,not args.skip_textures)
        print('Ready. Launch',folder/EXE)
        if os.name=='nt':os.startfile(str(folder))
    except (OSError,ValueError,KeyError,struct.error) as error:
        print('Installation stopped.',error)
        raise SystemExit(1)
