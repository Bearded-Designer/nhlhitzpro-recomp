"""Prepare and switch a separate offline copy of the US Windows recomp."""
import json
import os
import shutil
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path
from eras import BANKS, League, decode_exit, env_value, plan
from install import EXE, ROOT_FILES, XBE, check, is_link, video
from lineup import CODES, digest, require
from rink import switch_rink, VENUES
from profiles import LineBook, LineGuard, build_lines, selected

HERE = Path(__file__).resolve().parent
MEDIA_SHA='40aebe8fd77e40c91dae9f6e1b8801b5e8095536806c53ea8a4897c38c789e1d'
STAMP='hitz-eras-v1.json'

@contextmanager
def session_lock(root):
    """Keep two launchers from updating one exhibition folder."""
    path=root.parent/'.hitz-eras.lock'
    with path.open('a+b') as stream:
        if stream.tell()==0:
            stream.write(b'0')
            stream.flush()
        stream.seek(0)
        try:
            if os.name=='nt':
                import msvcrt
                msvcrt.locking(stream.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(stream,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError as exc:
            raise ValueError('Another Eras picker is already open. Close it first.') from exc
        yield

def replace_set(target, blobs):
    """Prepare complete tables before switching any of the live files."""
    with tempfile.TemporaryDirectory(dir=target, prefix='.switch-') as tmp:
        undo=[]
        for i,(rel,buf) in enumerate(blobs.items()):
            path=target/rel
            require(path.resolve().is_relative_to(target) and not is_link(path),'Unexpected link in game data.')
            staged=Path(tmp)/(str(i)+'.new')
            staged.write_bytes(buf)
            require(staged.read_bytes()==buf,'Failed to stage '+rel)
            shutil.copyfile(path,Path(tmp)/(str(i)+'.old'))
        try:
            for i,rel in enumerate(blobs):
                path=target/rel
                os.replace(Path(tmp)/(str(i)+'.new'),path)
                undo.append((Path(tmp)/(str(i)+'.old'),path))
            for rel,data in blobs.items():
                require((target/rel).read_bytes()==data,'Unexpected result for '+rel)
        except BaseException:
            for old,path in reversed(undo):
                os.replace(old,path)
            raise

class Game:
    def __init__(self,root,content,voices=True):
        self.root=root.resolve(strict=True)
        self.source=self.root/'game_files'
        self.dest=self.root.parent/('Hitz Eras' if voices else 'Hitz Eras - Stock Audio')
        self.binary=self.dest/EXE
        self.voices=voices
        self.content=content
        self.ready=False
        self.capture=False
        self.effects='both'
        require((self.root/EXE).is_file(),'Choose the original folder containing '+EXE)
        require(self.root!=self.dest,'Choose the original installation as the source.')
        check(content/'media.json', MEDIA_SHA)
        media=json.loads((content/'media.json').read_bytes())
        self.media=media
        check(self.source/'default.xbe',XBE)
        print('Verifying stock game files...',flush=True)
        for name,h in media['originals'].items():
            folder='FE' if name.endswith('.db') else 'Sound'
            check(self.source/folder/name,h)
        self.league=League(self.source/'FE',self.source/'Sound',media)
        self.profiles=LineBook(self.league,content.parent.parent/'Hitz_Lineups.json')
        self.line_guard=LineGuard(self.source,self.dest)
        self.stamp={'format':1,'source':str(self.root),'audio':voices,'release':MEDIA_SHA}
        if self.dest.exists():
            self.verify_copy()
            self.ready=True

    def verify_copy(self):
        marker=self.dest/STAMP
        require(not is_link(self.dest) and marker.is_file() and not is_link(marker)
                and json.loads(marker.read_bytes())==self.stamp,
                'A different folder already exists at '+str(self.dest)+'. Move it aside to keep both.')
        require((self.dest/EXE).is_file() and not is_link(self.dest/EXE),'Game executable missing.')
        game=self.dest/'game_files'
        for p in (game,game/'FE',game/'Sound',self.dest/'data'):
            require(p.is_dir() and not is_link(p),'Missing folder or unexpected directory link.')
        check(game/'default.xbe',XBE)
        check(game/'FE'/'rosters.db',self.media['originals']['rosters.db'])
        self.line_guard.inspect()
        for bank in BANKS:
            h=self.media[bank]['full'] if self.voices else self.media['originals'][bank+'.dat']
            check(game/'Sound'/(bank+'.dat'),h)

    def setup(self,textures=True):
        if self.ready:
            return
        for b in BANKS:
            if self.voices:
                check(self.content/(b+'.extra'),self.media[b]['extra'])
        print('Making one offline copy in',self.dest,flush=True)
        stage=Path(tempfile.mkdtemp(prefix='.hitz-eras-',dir=self.root.parent))
        try:
            def ignore(folder,names):
                return [n for n in names if n.lower() in ('udata','tdata','savedata','cache','titlecache')
                        or is_link(Path(folder)/n)]
            shutil.copytree(self.source,stage/'game_files',copy_function=shutil.copyfile,ignore=ignore)
            for f in ROOT_FILES:
                if (self.root/f).is_file():
                    shutil.copyfile(self.root/f,stage/f)
            if (self.root/'LICENSES').is_dir():
                shutil.copytree(self.root/'LICENSES',stage/'LICENSES',ignore=ignore)
            if self.voices:
                for b in BANKS:
                    target=stage/'game_files'/'Sound'/(b+'.dat')
                    require(target.stat().st_size==self.media[b]['base'],'Audio length mismatch')
                    with target.open('ab') as out,(self.content/(b+'.extra')).open('rb') as extra:
                        shutil.copyfileobj(extra,out,1024*1024)
                    check(target,self.media[b]['full'])
            (stage/'data').mkdir()
            (stage/'data'/'.moved-from-appdata').touch()
            video(self.root,stage,textures)
            (stage/STAMP).write_text(json.dumps(self.stamp),encoding='utf-8')
            require(not self.dest.exists(),'Destination already exists.')
            stage.rename(self.dest)
        except BaseException:
            shutil.rmtree(stage,ignore_errors=True)
            raise
        self.ready=True

    def apply(self,choices):
        require(self.ready,'Run setup first.')
        active=plan(*choices)
        files=dict(self.league.build(active,self.voices))
        lines=build_lines(self.league,self.line_guard.stock,active,choices,self.profiles.book)
        home=choices[1]
        host=CODES[active.index(home)]
        with switch_rink(self.dest,home,host,self.content.parent) as count:
            files.update(self.line_guard.prepare(lines))
            replace_set(self.dest/'game_files',files)
        self.line_guard.clear_if_stock()
        for key in choices[:2]:
            row=selected(self.profiles.book,key)
            if row:
                team=next(t for t in self.league.teams_list if t['id']==key)
                goalie=team['people'][row['order'][18]]
                print('Custom lineup',key,'/ starting goalie',goalie[0],goalie[2],flush=True)
        if home.startswith('M-'):
            print('Home rink:',VENUES[home[2:]]['venue'],' / ',host,'slot /',count,'texture overrides.',flush=True)
            if not count: print('Using original art until the surface IDs are mapped.',flush=True)
        else:
            print('Classic home rink. Eras artwork off.',flush=True)
        return active

    def session(self,choices,report):
        try:
            self.play(choices,report)
        finally:
            self.line_guard.restore(replace_set)

    def play(self,choices,report):
        while True:
            report('preparing',choices)
            self.apply(choices)
            env=dict(os.environ)
            env.pop('NHL_NETPLAY',None)
            env.pop('NHL_HITZ_RINK_CAPTURE',None)
            if self.capture:
                capture=self.dest/'data'/'rink_capture'
                capture.mkdir(exist_ok=True)
                require(not is_link(capture),'Unexpected capture folder link.')
                env['NHL_HITZ_RINK_CAPTURE']='1'
            env['NHL_DATA_DIR']=str(self.dest/'data')
            env['NHL_HITZ_ERAS']=env_value(*choices)
            if self.binary!=self.dest/EXE:
                from arena import cue_env
                env.update(cue_env(self,choices))
            print('Select in Exhibition:',choices[0], 'at', choices[1],flush=True)
            game=subprocess.Popen([str(self.binary)],cwd=self.dest,env=env)
            report('playing',choices)
            result=game.wait()
            requested=decode_exit(result)
            if requested is None:
                require(result==0,'Game exited with code 0x%08X. Check the Eras play log.'%(result&0xffffffff))
                return
            # The optional native ERAS tab deliberately asks for a fresh boot.
            choices=requested
