"""Optional Windows build of the native offline ERAS menu from the user's USA XBE."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
from install import EXE, XBE, check
from lineup import digest, require
from eras_game import HERE

UPSTREAM='https://github.com/dalves408/nhlhitzpro-recomp.git'
VERSION='3d9d59555f9977b1d8e910071d6437ee7b8e4ced'
TOOLKIT='f0f8a461496a4f23d9b0aeaa284b8d70ba7ab82b'

def run(folder,*args):
    subprocess.run(list(map(str,args)),cwd=folder,check=True)

def revision(folder):
    return subprocess.check_output(['git','rev-parse','HEAD'],cwd=folder,text=True).strip()

def build(game):
    require(os.name=='nt','The native menu builder requires 64-bit Windows.')
    source_xbe=game.source/'default.xbe'
    check(source_xbe,XBE)
    diff=HERE/'Native'/'eras.patch'
    work=HERE/'Native'/'work'
    # A separate output per source revision keeps rebuilds away from the stock EXE.
    signature=digest(diff.read_bytes())[:12]
    output=game.dest/('HitzEras-F1-'+signature+'.exe')
    if output.is_file():
        check(output,(work/(signature+'.sha256')).read_text().strip())
        return output
    print('Building the Windows in-game ERAS menu. This can take a while.')
    print('This uses the pinned recomp and toolkit from GitHub and Capstone in a local Python environment.')
    require(sys.version_info[:2]==(3,12),'Use 64-bit Python 3.12 for source generation.')
    for exe in ['git','cmake']:
        require(shutil.which(exe) is not None,exe+' is required on PATH. See README.md.')
    work.mkdir(parents=True,exist_ok=True)
    src=work/('src-'+signature)
    if not src.exists():
        run(work,'git','clone','-c','core.autocrlf=false','--no-checkout',UPSTREAM,src)
        run(src,'git','checkout','--detach',VERSION)
    require(revision(src)==VERSION,'Wrong source checkout. Move the Native/work folder aside and retry.')
    tool=src/'tools'/'xboxrecomp'
    if not (tool/'.git').exists():
        run(src,'git','submodule','update','--init','--recursive','--','tools/xboxrecomp')
    require(revision(tool)==TOOLKIT,'Wrong toolkit revision.')
    if not (src/'native/src/hitz_eras.h').is_file():
        run(src,'git','apply','--check',diff)
        run(src,'git','apply',diff)
    run(src,'git','apply','--check','--reverse',diff)
    xbe=src/'game_files'/'default.xbe'
    xbe.parent.mkdir(exist_ok=True)
    if not xbe.exists():
        shutil.copyfile(source_xbe,xbe)
    check(xbe,XBE)
    python=work/'venv'/'Scripts'/'python.exe'
    if not python.is_file():
        run(work,sys.executable,'-m','venv',work/'venv')
    run(src,python,'-m','pip','install','--disable-pip-version-check','-r','requirements.txt')
    completed=src/'analysis'/'eras-prepared'
    if not completed.is_file():
        run(src,python,'scripts/prepare.py','--full')
        completed.write_text(VERSION)
    run(src,'cmake','-S','native','-B','native/build-release','-G','Visual Studio 17 2022','-A','x64','-DNHL_RELEASE=ON')
    run(src,'cmake','--build','native/build-release','--config','Release','--target','nhl_hitz_pro_recomp','--parallel','2')
    built=src/'native'/'build-release'/'Release'/EXE
    expected=digest(built.read_bytes())
    temp=work/(signature+'.tmp')
    shutil.copyfile(built,temp)
    check(temp,expected)
    (work/(signature+'.sha256')).write_text(expected)
    with temp.open('rb') as src_file,output.open('xb') as dest:
        shutil.copyfileobj(src_file,dest)
    temp.unlink()
    check(output,expected)
    return output
