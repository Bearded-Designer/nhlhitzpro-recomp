"""Install only the node code in ComfyUI. Leave the Python environments separate."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import zipfile
import time

HERE = Path(__file__).resolve().parent
DEFAULT = HERE.parent
NODE = 'HitzAnnouncerStudio'
MARK = 'hitz-local.json'
IDENT = 'Hitz Announcer Studio v1'
FILES = ('__init__.py','worker.py','overnight.py')

def kit_check(kit):
    req = ['voices.py','Players.json','Events.json','Cast_Designs.json','References/index.json',
           'game_audio.py','Setup_4090.cmd','Play_With_Voices.cmd','Make_Pilot.cmd']
    if not all((kit/f).is_file() for f in req):
        raise ValueError('Choose an extracted Hitz_ComfyUI_Overnight, Hitz_ComfyUI_4090 or Hitz_Voices_4090 folder.')
    data = json.loads((kit/'References/index.json').read_bytes())
    for tag,row in data.items():
        if tag not in ('flow','intro','rush','finish','explain','groan','laugh','pa','home'):
            raise ValueError('Unexpected reference index.')
        if hashlib.sha256((kit/'References'/(tag+'.wav')).read_bytes()).hexdigest()!=row['sha256']:
            raise ValueError('Restore the original reference WAVs.')
    if len(data)!=9: raise ValueError('Missing Hitz reference WAVs.')

def find_nodes(path):
    p=Path(path).expanduser().resolve()
    if p.is_dir() and p.name.lower()=='custom_nodes':return p
    for d in (p/'custom_nodes',p/'ComfyUI'/'custom_nodes'):
        if d.is_dir():return d.resolve()
    raise ValueError('Choose the existing custom_nodes folder for the ComfyUI you actually run.')

def choose_nodes():
    try:
        import tkinter as tk
        from tkinter import filedialog
        r=tk.Tk();r.withdraw()
        try:
            r.attributes('-topmost',True)
            p=filedialog.askdirectory(parent=r,title='Select the custom_nodes folder for your local ComfyUI',mustexist=True)
        finally:r.destroy()
        if not p:raise SystemExit('Cancelled. No files copied.')
        return p
    except (ImportError,RuntimeError,OSError) as exc:
        print('Folder picker unavailable.',str(exc))
    except Exception as exc:
        if type(exc).__name__!='TclError':raise
    return input('Paste your custom_nodes folder and press Enter: ').strip().strip('"')

def install(nodes,kit):
    kit=Path(kit).resolve()
    kit_check(kit)
    parent=find_nodes(nodes)
    dest=parent/NODE
    if dest.is_symlink() or (getattr(dest,'is_junction',lambda:False)()):
        raise ValueError('Move the linked HitzAnnouncerStudio folder aside before installing.')
    if dest.exists():
        marker=dest/MARK
        if not marker.is_file() or json.loads(marker.read_bytes()).get('installed_by')!=IDENT:
            raise ValueError('This folder already belongs to another installation. Nothing written.')
        unknown={p.name for p in dest.iterdir()}-set(FILES)-{MARK,'__pycache__'}
        if unknown:raise ValueError('Keep your modified node folder by moving it aside first.')
    cfg={'kit':str(kit),'installed_by':IDENT,'bundle':str(DEFAULT)}
    payload={f:(HERE/'nodes'/f).read_bytes() for f in FILES}
    payload[MARK]=json.dumps(cfg,indent=2).encode()
    if dest.exists() and all((dest/k).is_file() and (dest/k).read_bytes()==b for k,b in payload.items()):
        print('Already connected to',kit);return dest
    with tempfile.TemporaryDirectory(dir=parent,prefix='.hitz-') as tmp:
        stage=Path(tmp)/'new';stage.mkdir()
        for k,b in payload.items():(stage/k).write_bytes(b)
        old=Path(tmp)/'old'
        if dest.exists():
            history=DEFAULT/'Node_Backups';history.mkdir(exist_ok=True)
            archive=history/f'hitz_node_{time.time_ns()}.zip'
            with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
                for f in FILES+(MARK,):
                    if (dest/f).is_file():z.write(dest/f,f)
            print('Previous node settings backed up to',archive)
            dest.rename(old)
        try:stage.rename(dest)
        except BaseException:
            if old.exists():old.rename(dest)
            raise
    return dest

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--nodes',type=Path)
    a.add_argument('--kit',type=Path)
    opt=a.parse_args()
    print('HITZ  /  ComfyUI setup\nClose ComfyUI before installing. No ComfyUI packages are changed.')
    kit=opt.kit or DEFAULT
    exe=Path('.venv/Scripts/python.exe')
    if not opt.kit and not (kit/exe).is_file():
        print('Already have Hitz_ComfyUI_4090 or Hitz_Voices_4090? Paste its folder with .venv here.')
        choice=input('Enter to use this folder, or paste the existing kit folder: ').strip().strip('"')
        if choice:kit=Path(choice)
    kit=kit.resolve()
    kit_check(kit)
    print('Voice kit:',kit)
    print('Choose your active custom_nodes folder. Portable installs can also select their ComfyUI folder.')
    n=opt.nodes or choose_nodes()
    if not n:raise SystemExit('Cancelled.')
    dest=install(n,kit)
    # Remember an older kit only for the export helper, never in a workflow.
    link=HERE/'linked-kit.json'
    if kit!=DEFAULT.resolve():
        link.write_text(json.dumps({'kit':str(kit)}),encoding='utf8')
    else:link.unlink(missing_ok=True)
    print('Installed in',dest)
    print('Restart ComfyUI. Drag Workflows/00_Check_Audio.json onto the canvas and run it.')
    if not (kit/exe).is_file():print('For synthesis, also run Setup_4090.cmd in',kit)
    print('For a batch, try 06_Sound_Check.json, then 07_Overnight.json.')
    print('Generated takes and game files will go into',kit)
if __name__=='__main__':
    try:main()
    except (OSError,ValueError,KeyError) as exc:raise SystemExit('Setup stopped. '+str(exc))
