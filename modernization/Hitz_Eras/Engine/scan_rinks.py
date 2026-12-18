"""Make a local reference sheet of the user's stock rink textures. Never contacts an upload service."""
from collections import Counter
from io import BytesIO
from pathlib import Path
import argparse,base64,csv,hashlib,io,json,os,re,subprocess,sys,tempfile,zipfile
from install import DEFAULT, is_link
from lineup import CODES,require
from rink import HERE, FOLDER, ROLES, HEX, read_map

# File lengths from the revision 1.1.6 USA disc manifest, in title slot order.
STADIA=dict(zip(CODES,'ana atl bos buf cgy car chi col clm dal det edm fla la min mtl nsh nj nyi nyr ott phi phx pit sj stl tb tor van wsh'.split()))
SIZES=dict(zip(CODES,(1576264,1418668,1322228,1294860,1366088,1402808,1345464,1384980,1466528,1466932,
                     1488376,1300264,1705484,1415940,1445084,1458188,1447812,1511596,1488376,1477308,
                     1479964,1481556,1281144,1345464,1578992,1274240,1278416,1481556,1576264,1554416)))
def safe_dir(path):
    return path.is_dir() and not is_link(path)

def inputs(root,include_logos=False,team_art=False):
    # Restrict the scan to the chosen installation's named folders.
    folders=[]
    if safe_dir(root/'data'): folders.append(root/'data'/'texture_pack')
    folders.append(root/'texture_pack')
    found={}
    def gather(folder,cat):
        if not safe_dir(folder):return
        for parent,dirs,files in os.walk(folder):
            current=Path(parent)
            dirs[:]=[d for d in sorted(dirs) if d.lower()!=FOLDER.lower() and not d.startswith('.') and safe_dir(current/d)]
            if len(current.relative_to(folder).parts)>=2:dirs.clear()
            for name in sorted(files):
                ident=name[:16].upper()
                if not HEX.fullmatch(ident) or len(name)<=20 or name[-4:].lower() not in ('.dds','.png','.bmp'):continue
                f=current/name
                if not f.is_file() or is_link(f):continue
                if ident not in found or (found[ident][1].suffix.lower()!='.dds' and f.suffix.lower()=='.dds'):
                    found[ident]=(cat,f)
    categories=['logos','jerseys'] if team_art else (['rink','logos'] if include_logos else ['rink'])
    for parent in folders:
        if safe_dir(parent):
            for category in categories:
                gather(parent/category,category)
    if team_art:return found
    for sibling in ('Hitz Eras','Hitz Eras - Stock Audio'):
        g=root.parent/sibling
        if safe_dir(g) and safe_dir(g/'data') and (g/'hitz-eras-v1.json').is_file():
            gather(g/'data'/'rink_capture','capture')
    return found

def stadium(root):
    game=root/'game_files'
    base=game/'Stadium'
    if not safe_dir(game) or not safe_dir(base):return {}
    return {slot:base/(name+'.xtp') for slot,name in STADIA.items()
            if (base/(name+'.xtp')).is_file() and not is_link(base/(name+'.xtp'))
            and (base/(name+'.xtp')).stat().st_size==SIZES[slot]}

def thumbnails(setup):
    try:
        from PIL import Image
        return Image
    except ImportError:pass
    dep=HERE/'RinkTools'
    if dep.is_dir() and not is_link(dep):
        sys.path.insert(0,str(dep))
        try:
            from PIL import Image
            return Image
        except ImportError:pass
    if not setup:return None
    print('Installing Pillow for DDS thumbnails in Engine/RinkTools. This is the only download for the scanner.')
    try:
        dep.mkdir(exist_ok=True)
        require(not is_link(dep),'Unexpected RinkTools folder link.')
        subprocess.run([sys.executable,'-m','pip','install','--disable-pip-version-check','--only-binary=:all:',
                        '--target',str(dep),'Pillow>=11.3,<14'],check=True)
        if str(dep) not in sys.path: sys.path.insert(0,str(dep))
        from PIL import Image
        return Image
    except (ImportError,OSError,subprocess.CalledProcessError):
        print('Thumbnail decoder unavailable. Preparing the local file inventory.')
        return None

def thumb(image,file):
    with image.open(file) as im:
        w,h=im.size
        require(1<=w<=8192 and 1<=h<=8192 and w*h<=16777216,'Out of range')
        im.thumbnail((232,138))
        back=image.new('RGB',im.size,(94,113,132))
        bg=im.convert('RGBA')
        back.paste(bg,mask=bg.getchannel('A'))
        b=BytesIO()
        back.save(b,'JPEG',quality=87)
        return w,h,b.getvalue()

def unique(path):
    if not path.exists() and not path.is_symlink():return path
    for j in range(2,10000):
        p=path.with_name(path.stem+'_'+str(j)+path.suffix)
        if not p.exists() and not p.is_symlink():return p
    raise ValueError('Move old reports into a different folder before retrying.')

def collect(root,out,setup=True,logos=False,sources=False):
    seen=inputs(root,logos)
    source=stadium(root)
    require(seen or source,'No recognized US stadium files or hashed rink textures. Select the original recomp folder.')
    print('Found',len(seen),'texture IDs and',len(source),'original stadium packs.')
    decoder=thumbnails(setup) if seen else None
    deck=[]
    index=io.StringIO(newline='')
    rows=csv.writer(index)
    rows.writerow(['id','category','width','height','sample'])
    output=unique(out/'Rink_Report.zip')
    html=unique(out/'Rink_Mapper.html')
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        archive=Path(tmp)/'report.zip'
        with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED) as z:
            for i,(ident,(cat,file)) in enumerate(sorted(seen.items())):
                if i%100==0:print('Scanning',i+1,'of',len(seen),flush=True)
                w=h=0
                url=sample=''
                if decoder:
                    try:
                        w,h,jpeg=thumb(decoder,file)
                        sample='samples/'+ident+'.jpg'
                        url='data:image/jpeg;base64,'+base64.b64encode(jpeg).decode()
                        z.writestr(sample,jpeg)
                    except (OSError,ValueError,NotImplementedError,OverflowError,SyntaxError,decoder.DecompressionBombError):
                        print('No preview for',ident)
                rows.writerow([ident,cat,w,h,sample])
                deck.append([ident,cat,w,h,url])
            z.writestr('textures.csv',index.getvalue().encode())
            info={slot:dict(length=p.stat().st_size,file=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for slot,p in source.items()}
            z.writestr('stadium.json',json.dumps(info,indent=2))
            pictures=sum(1 for item in deck if item[-1])
            # Only verified-length league .xtp files, never a game executable, save, or speech bank.
            if source and (sources or not pictures):
                print('Including',len(source),'original NHL Stadium/*.xtp files in this LOCAL report for offline analysis.')
                for slot,path in source.items():
                    z.write(path,'Stadium/'+path.name)
            if deck:
                existing=read_map(out/'rink_map.json')
                doc=(HERE/'mapper.html').read_text(encoding='utf-8')
                data=dict(deck=deck,roles=list(ROLES),slots=CODES,mapping=existing)
                doc=doc.replace('/*COLLECTION*/null',json.dumps(data,separators=(',',':')).replace('<','\\u003c'))
                html.write_text(doc,encoding='utf-8')
                z.writestr('Rink_Mapper.html',doc.encode('utf-8'))
                print('Optional local mapper:',html)
        with zipfile.ZipFile(archive) as z:require(z.testzip() is None,'Report did not verify.')
        require(not output.exists(),'Duplicate report')
        archive.rename(output)
    print('Saved',output,'with',pictures,'thumbnail(s).')
    print('This report stays on your PC. Review its contents before sharing privately.')
    return output,html if deck else None

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--game',type=Path,default=DEFAULT)
    parser.add_argument('--no-pip',action='store_true')
    parser.add_argument('--logos',action='store_true')
    parser.add_argument('--include-stadium',action='store_true')
    args=parser.parse_args()
    root=args.game
    if not (root/'game_files').is_dir() and not (root/'texture_pack').is_dir():
        root=Path(input('Paste the folder containing the recomp, then press Enter: ').strip().strip('"'))
    if root.name.lower()=='game_files':root=root.parent
    try:
        report,mapper=collect(root.resolve(strict=True),HERE.parent,not args.no_pip,args.logos,args.include_stadium)
        if os.name=='nt' and mapper:os.startfile(mapper)
    except (OSError,ValueError) as exc:
        print('Scanner stopped.',exc)
        raise SystemExit(1)
