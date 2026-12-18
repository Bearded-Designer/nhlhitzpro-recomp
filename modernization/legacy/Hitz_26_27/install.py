"""Install a Hitz roster profile beside the user's game. Python 3.9+ standard library."""
from pathlib import Path
import argparse,hashlib,json,os,shutil,struct,tempfile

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

def install(root,profile,content,voices=True):
    if profile not in PROFILES:raise ValueError('Unknown profile')
    root=root.resolve(strict=True)
    source=root/'game_files'
    dest=root.parent/('Hitz 26-27 '+profile+('' if voices else ' Rosters'))
    if dest.exists():raise FileExistsError(f'{dest} already exists. Nothing was replaced.')
    if not (root/EXE).is_file():raise FileNotFoundError(f'Cannot find {EXE} in {root}')
    m=json.loads((content/'manifest.json').read_text(encoding='utf-8'))
    print('Checking installation and patch...',flush=True)
    check(source/'default.xbe',XBE)
    banks=['BaSpeech'] if voices else []
    if voices and 'announcer' in m['output']:banks.append('announcer')
    fe=['players.db','teams.db','rosters.db','lineups.db']
    original=['FE/'+f for f in fe]+['Sound/'+b+x for b in banks for x in ('.dat','.hdr')]
    for rel in original:check(source/rel,m['input'][rel])
    for rel in [profile+'/'+f for f in fe[:2]]+[b+'.patch' for b in banks]+[profile+'/'+b+'.hdr' for b in banks]:
        check(content/rel,m['payload'][rel])
    print('Preparing a separate game folder. Your original files stay in place.',flush=True)
    staging=Path(tempfile.mkdtemp(prefix='.hitz-stage-',dir=root.parent))
    try:
        game=staging/'game_files'
        def skip(folder,files):
            return [n for n in files if n.lower() in ('udata','tdata','savedata','cache','titlecache')
                    or (Path(folder)/n).is_symlink()]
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
    args=parser.parse_args()
    try:
        if not args.game.is_dir():
            args.game=Path(input('Paste the folder containing the game EXE: ').strip().strip('"'))
        if not args.profile:
            for i,profile in enumerate(PROFILES,1):print(i,profile)
            answer=input('Choose your two extra teams [1]: ').strip() or '1'
            if answer not in list('123456'):raise ValueError('Choose a number from 1 to 6.')
            args.profile=PROFILES[int(answer)-1]
            if not args.rosters_only:args.rosters_only=input('Include synthetic player calls? [Y/n] ').strip().lower().startswith('n')
        folder=install(args.game,args.profile,BASE/'Content',not args.rosters_only)
        print('Ready. Launch',folder/EXE)
        if os.name=='nt':os.startfile(str(folder))
    except (OSError,ValueError,KeyError,struct.error) as error:
        print('Installation stopped.',error)
        raise SystemExit(1)
