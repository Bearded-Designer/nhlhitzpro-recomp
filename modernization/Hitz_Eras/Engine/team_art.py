"""Optional local contact sheet for hi-res jerseys and logos. No texture replacement or uploading."""
import argparse,csv,io,os,tempfile,zipfile
from pathlib import Path
from install import DEFAULT
from scan_rinks import HERE,inputs,unique,thumbnails,thumb
from lineup import require

def inspect_art(root,out,setup=True):
    files=inputs(root,team_art=True)
    require(files,'No named logos or jerseys folders found in the hi-res pack. The line editor works without them.')
    image=thumbnails(setup)
    report=unique(out/'Team_Art_Report.zip')
    items=io.StringIO(newline='')
    w=csv.writer(items)
    w.writerow(['texture','category','width','height','preview'])
    cards=[]
    hits=0
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        archive=Path(tmp)/'team-art.zip'
        with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED) as z:
            for j,(ident,(category,path)) in enumerate(sorted(files.items(),key=lambda e:(e[1][0],e[0]))):
                if j%100==0: print('Reading',j+1,'of',len(files),flush=True)
                width=height=0
                sample=''
                if image:
                    try:
                        width,height,raw=thumb(image,path)
                        sample=category+'/'+ident+'.jpg'
                        z.writestr(sample,raw)
                        hits+=1
                    except (OSError,ValueError,NotImplementedError,OverflowError,SyntaxError,image.DecompressionBombError):
                        pass
                w.writerow([ident,category,width,height,sample])
                visual=f'<img loading="lazy" alt="" src="{sample}">' if sample else '<b>Index only</b>'
                cards.append(f'<section>{visual}<code>{ident}</code>{category} · {width} × {height}</section>')
            z.writestr('team_art.csv',items.getvalue().encode('utf-8'))
            html="""<!doctype html><meta charset="utf-8"><title>Hitz Eras · Team art</title>
<style>body{background:#0c1a2e;color:#dfedff;margin:24px;font:14px system-ui}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(244px,1fr));gap:14px}
section{background:#1a304c;padding:10px;border-radius:10px}img,b{height:138px;width:100%;display:block;object-fit:contain}code{display:block;margin:9px 0 5px;color:#7dcfee}</style>
<h1>Team art inventory</h1><p>Images from the installed texture pack. Select a 16-character ID to identify a surface.</p><main>"""+''.join(cards)+'</main>'
            z.writestr('Team_Art.html',html.encode('utf-8'))
        with zipfile.ZipFile(archive) as z:require(z.testzip() is None,'Team art report failed validation.')
        require(not report.exists(),'An existing report uses that name.')
        archive.rename(report)
    print('Saved',report,'with',hits,'previews and',len(files),'IDs. Extract it to view Team_Art.html.')
    print('No files were sent and no game artwork changed.')
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--game',type=Path,default=DEFAULT)
    p.add_argument('--no-pip',action='store_true')
    a=p.parse_args()
    root=a.game
    if not (root/'game_files').is_dir() and not (root/'texture_pack').is_dir():
        root=Path(input('Original recomp folder: ').strip().strip('"'))
    if root.name.lower()=='game_files':root=root.parent
    try:inspect_art(root.resolve(strict=True),HERE.parent,not a.no_pip)
    except (OSError,ValueError) as exc:
        print(exc)
        raise SystemExit(1)
