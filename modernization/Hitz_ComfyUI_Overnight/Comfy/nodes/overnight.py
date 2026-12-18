"""One local, resumable Qwen batch process for Hitz. Nothing here ships to the game."""
import contextlib, csv, gc, html, importlib.util, io, json, os, re, secrets, shutil, sys, time, traceback, wave
from pathlib import Path
from collections import Counter, defaultdict
from dataclasses import dataclass

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import worker as w
from worker import v,ROOT,check,atomic,as_json,sha,RATE,wav,raw_audio,fingerprint
import numpy as np
import game_audio
BUNDLE=Path(json.loads((HERE/'hitz-local.json').read_bytes())['bundle'])
OUT=ROOT/'Overnight'
VERSION='Hitz overnight 2'
VOICE_ORDER=('name','up','full','to','now','by','by2','normal','goal')
EXAMPLES=['EDM-00','NYR-18','EDM-03','BOS-02','ANA-00','PIT-00']
TEST_KEYS=['react-1506','react-0130','react-0530','react-0420','react-1510','react-0000']+[
    slot+'-'+style for style in ('up','to','goal') for slot in EXAMPLES]
class Paused(Exception):pass

def settings(c):
    check(c['cast'] in ('hitz','box','both') and c['scope'] in ('names','game','all','speech','check'),'Choose a valid scope.')
    check(c['mode'] in ('full','tone') and type(c['bs'])==int and c['bs'] in (1,2,4,8),'Check model settings.')
    w.bounded(c['retries'],0,4);w.bounded(c['gap'],50,950)
    check(type(c['export'])==type(c['awake'])==bool,'Invalid switch setting.')
    return ('hitz','box') if c['cast']=='both' else (c['cast'],)
def targets(scope):
    if scope=='check':return list(TEST_KEYS)
    items=[] if scope=='names' else list(v.EVENTS)
    if scope in ('all','speech'):items+=list(v.SCENES)
    if scope!='speech':
        items.extend(k+'-'+s for s in VOICE_ORDER for k in sorted(v.PLAYERS))
    return items
def csv_bytes(rows):
    buf=io.StringIO(newline='')
    csv.writer(buf).writerows(rows)
    return buf.getvalue().encode('utf-8-sig')
def pronunciations():
    dest=OUT/'Pronunciations.csv'
    hdr=['Player_ID','Display_name','Spoken_first','Spoken_last']
    if not dest.exists():
        rows=[[k,' '.join(p['info'][:2]),'',''] for k,p in sorted(v.PLAYERS.items())]
        atomic(dest,csv_bytes([hdr]+rows))
    result={};seen=set()
    with dest.open('r',encoding='utf-8-sig',newline='') as f:
        tbl=csv.DictReader(f)
        check(tbl.fieldnames==hdr,'Restore the column headings in Overnight/Pronunciations.csv.')
        for row in tbl:
            slot=row['Player_ID'].strip()
            check(slot in v.PLAYERS and slot not in seen and None not in row and None not in row.values(),'Invalid pronunciation row for '+slot)
            seen.add(slot)
            a,b=[row[h].strip() for h in hdr[2:]]
            if not (a or b):continue
            check(all(len(x)<=65 and not x.startswith(('=','+','-','@')) and '\n' not in x for x in [a,b]),'Check the spelling in '+slot)
            orig=v.PLAYERS[slot]['info']
            result[slot]=(a or orig[0],b or orig[1])
    return result
def lines_for(p,k,overrides):
    lines=v.address(p,k)
    if k in v.ALL_NAMES:
        player,style=k.rsplit('-',1)
        if player in overrides:
            a,b=overrides[player]
            words={'name':b,'by':'By '+b,'by2':'By '+b+'!','to':'To '+b,'now':'Now '+b,
                'up':b+'!','full':a+' '+b,'normal':a+' '+b,'goal':a+' '+b+'!'}
            lines=[[lines[0][0],words[style]]]
    return lines

@contextlib.contextmanager
def session(awake):
    OUT.mkdir(exist_ok=True,parents=True)
    with (OUT/'job.lock').open('a+b') as lock:
        lock.seek(0,2)
        if not lock.tell():lock.write(b'1');lock.flush()
        lock.seek(0)
        try:
            if os.name=='nt':
                import msvcrt
                msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError as exc:raise ValueError('There is already an active batch in this kit.') from exc
        if os.name=='nt' and awake:
            import ctypes
            from ctypes import wintypes
            change=ctypes.windll.kernel32.SetThreadExecutionState
            change.argtypes=[wintypes.DWORD];change.restype=wintypes.DWORD
            if not change(0x80000001):print('Windows could not suspend idle sleep. Check power settings.')
        try:yield
        finally:
            if os.name=='nt' and awake:change(0x80000000)

class Engine(w.LocalVoice):
    def generate(self,ref,texts,mode,seed):
        import torch
        self.load('base')
        key=(ref['sha'],mode);tone=mode=='tone'
        if key not in self.cache:
            self.cache[key]=self.net.create_voice_clone_prompt(ref_audio=(raw_audio(ref['raw']),RATE),
                ref_text=None if tone else ref['words'],x_vector_only_mode=tone)
        torch.manual_seed(seed)
        with torch.inference_mode():
            ys,sr=self.net.generate_voice_clone(text=texts,language=['English']*len(texts),
                voice_clone_prompt=self.cache[key],non_streaming_mode=True,do_sample=True,
                temperature=.86,top_k=45,max_new_tokens=min(405,max(65,35+max(len(t.split()) for t in texts)*10)))
        check(len(ys)==len(texts) and sr==RATE,'Unexpected Qwen output dimensions.')
        out=[]
        for x in ys:
            try:out.append(wav(v.clean(x,sr)))
            except (ValueError,IndexError,FloatingPointError) as exc:out.append(str(exc))
        return out
    def release(self):
        self.cache.clear();self.kind=None;self.net=None;gc.collect()
        if 'torch' in sys.modules:sys.modules['torch'].cuda.empty_cache()

@dataclass
class Item:
    pack:str
    key:str
    lines:list
    path:Path
    stamp:str
    gap:int
    stale:bool=False

def validate(x,k):
    sec=len(x)/RATE
    check(.09<=sec<=15.45 and np.isfinite(x).all(),'Invalid duration or samples.')
    check(np.mean(abs(x)>=.999)<.01,'Clipped audio.')
    x=x-np.mean(x)
    check(np.max(abs(x))>=.005 and float(np.mean(x*x))>1e-6,'Silent or very quiet read.')
    warn=''
    if k in v.ALL_NAMES:
        limit=3.2 if game_audio.game_bank(k)=='announcer' else 2.2
        check(sec<=limit,'Player call over %.1f seconds.'%limit)
        if sec<.24 or sec>limit*.93:warn='Check name timing.'
    elif k in v.EVENTS:
        t=v.EVENTS[k]['seconds']
        check(sec<=max(t+1.5,t*1.5),'Longer than this game slot allows.')
        if sec>max(t+.36,t*1.13):warn='Check possible overlap.'
        if sec<.18:warn='Check short reaction.'
    return round(sec,4),warn

def valid_existing(path,k):
    try:
        data=path.read_bytes()
        # Use the exporter's frame count check, including in older linked kits.
        x,sr=game_audio.read_pcm(path)
        if sr!=RATE:
            from scipy.signal import resample_poly
            import math
            div=math.gcd(RATE,sr)
            x=resample_poly(x-np.mean(x),RATE//div,sr//div)
        sec,warn=validate(x,k)
        return sha(data),sec,warn
    except (OSError,RuntimeError,ValueError,EOFError,wave.Error,ImportError) as exc:
        return None,0,str(exc) or 'Unrecognized WAV.'
def label(item):
    if item.key in v.EVENTS:return v.EVENTS[item.key]['title']
    if item.key in v.SCENES:return 'Preview only'
    slot,style=item.key.rsplit('-',1)
    return ' '.join(v.PLAYERS[slot]['info'][:2])+' / '+style

def duration(s):
    m=max(1,round(s/60))
    if s<60:return 'under a minute'
    return (str(m//60)+'h ' if m>=60 else '')+str(m%60)+'m'

def put(path,data):
    for i in range(4):
        try:atomic(path,data);return
        except PermissionError:
            if i==3:raise
            time.sleep(.1*(1+i))

class Job:
    def __init__(self,folder,cfg,engine=None):
        self.folder=folder;self.cfg=cfg;self.packs=settings(cfg);self.keys=targets(cfg['scope'])
        self.total=len(self.keys)*len(self.packs);self.bs=cfg['bs']
        self.engine=engine or Engine()
        self.refs={};self.reuse={};self.stats=Counter();self.rows=[];self.flags=[];self.examples={}
        self.start=time.monotonic();self.last=0;self.gen_start=None;self.phase='Checking voice kit'
        self.hint='';self.archive=None;self.queue_size=0;self.export_pct=0;self.end=False
        self.serial_fail=0;self.reads=0;self.model_time=0
    def stop(self):
        if (self.folder/'STOP').exists():raise Paused()
    def report(self,force=False):
        now=time.monotonic()
        if not force and now-self.last<2:return
        self.last=now
        done=len(self.rows);pct=done/self.total
        progress=round(pct*(950 if self.cfg['export'] and self.cfg['scope']!='check' else 999))
        if self.phase.startswith('Packing'):progress=int(950+49*self.export_pct)
        if self.end and self.phase.startswith('Complete'):progress=1000
        eta='Estimating after the first few groups'
        processed=max(0,len(self.rows)-(self.total-self.queue_size))
        if self.phase=='Recording' and processed>=8 and self.gen_start:
            eta='Recording time left, roughly '+duration((now-self.gen_start)*max(0,self.total-done)/processed)
        if self.phase.startswith('Packing'):eta='Preparing Xbox ADPCM audio'
        if self.end:eta='Elapsed '+duration(now-self.start)
        detail=dict(job=self.folder.name,phase=self.phase,total=self.total,done=done,progress=progress,
                    stats=dict(self.stats),eta=eta,batch_size=self.bs,review=len(self.flags),detail=self.hint)
        put(self.folder/'progress.json',as_json(detail))
        write_status(self,detail)
        print(time.strftime('%H:%M:%S'),self.phase,done,'/',self.total,'|',eta,'|',self.hint[:100],flush=True)
    def row(self,item,status,sec=0,note='',tries=0):
        self.stats[status]+=1
        d=[item.pack,item.key,label(item),status,sec,note,tries,str(item.path.relative_to(ROOT)),
           ' / '.join(a+' | '+b for a,b in item.lines)]
        self.rows.append(d)
        if note:self.flags.append(d)
        if status not in ('Failed','Protected issue') and (item.key in TEST_KEYS or len(self.examples)<10 or self.cfg['scope']=='check'):
            self.examples[(item.pack,item.key)]=item.path
    def build(self):
        overrides=pronunciations()
        roles=dict.fromkeys(role for p in self.packs for k in self.keys for role,_ in v.address(p,k))
        for role in roles:
            self.stop()
            self.hint='Preparing '+role
            self.report()
            self.refs[role]=w.reference(self.engine,role,None,True)
        self.phase='Checking saved recordings';self.hint='';self.report(True)
        pending=[]
        for k in self.keys:
            for p in self.packs:
                self.stop()
                lines=lines_for(p,k,overrides);gap=self.cfg['gap'] if len(lines)>1 else 0
                sig=fingerprint([VERSION,self.cfg['mode'],lines,gap,[self.refs[a]['sha'] for a,_ in lines]])
                base=OUT/'SoundCheck' if self.cfg['scope']=='check' else OUT/'Previews' if k in v.SCENES else ROOT/'GamePacks'
                path=base/p/(k+'.wav')
                it=Item(p,k,lines,path,sig,gap)
                if path.exists():
                    digest,sec,note=valid_existing(path,k)
                    try:side=json.loads(path.with_suffix('.json').read_bytes())
                    except (OSError,ValueError):side={}
                    ours=isinstance(side,dict) and side.get('source')==VERSION and side.get('pack')==p and side.get('id')==k
                    intact=ours and digest and side.get('sha256')==digest
                    if intact and side.get('stamp')==sig:
                        self.row(it,'Resumed',sec,note)
                        if len(lines)==1:self.reuse[sig]=path
                        self.report();continue
                    if not ours or (digest and not intact) or path.is_symlink():
                        self.row(it,'Protected' if digest else 'Protected issue',sec,note or ('' if digest else 'Inspect existing recording.'))
                        self.report();continue
                    it.stale=True
                if k in TEST_KEYS and self.cfg['scope']!='check':
                    example=OUT/'SoundCheck'/p/(k+'.wav')
                    try:
                        data=example.read_bytes()
                        receipt=json.loads(example.with_suffix('.json').read_bytes())
                        usable=(receipt.get('source')==VERSION and receipt.get('stamp')==it.stamp and
                                receipt.get('sha256')==sha(data) and receipt.get('id')==k and receipt.get('pack')==p)
                    except (OSError,ValueError,AttributeError):usable=False
                    if usable:
                        self.save(it,data,0,receipt['seeds'],shared=True)
                        continue
                pending.append(it)
            self.report()
        self.queue_size=len(pending)
        return pending
    def infer(self,role,texts):
        self.stop()
        seed=secrets.randbelow(2**30)
        start=time.monotonic();problem=None
        try:
            reads=self.engine.generate(self.refs[role],texts,self.cfg['mode'],seed)
            check(len(reads)==len(texts),'Unexpected number of performances.')
        except (ImportError,FileNotFoundError,PermissionError):raise
        except Exception as exc:
            problem=str(exc) or type(exc).__name__
            if any(tag in problem.lower() for tag in ['setup_4090','cuda is unavailable','unexpected model','driver version','illegal memory access','device-side assert','no nvidia','missing weights']):
                raise
        elapsed=time.monotonic()-start
        if problem is None:
            self.model_time+=elapsed;self.reads+=len(texts)
            return [(raw,seed) for raw in reads]
        print('Group error:',problem,flush=True)
        oom=any(x in problem.lower() for x in ('out of memory','cublas_status_alloc','cuda error: memory','outofmemory'))
        if oom:
            self.engine.release()
            self.bs=max(1,min(self.bs,len(texts)//2))
            self.hint='GPU memory tight. Reducing to '+str(self.bs)+' at a time.'
            self.report(True)
        if len(texts)>1:
            n=len(texts)//2
            return self.infer(role,texts[:n])+self.infer(role,texts[n:])
        return [(problem,seed)]

    def save(self,it,data,tries,seeds,parts=None,shared=False):
        x=raw_audio(data);sec,warn=validate(x,it.key)
        meta=dict(source=VERSION,pack=it.pack,id=it.key,lines=it.lines,gap=it.gap,mode=self.cfg['mode'],
                  seeds=seeds,stamp=it.stamp,sha256=sha(data),synthetic=True,seconds=sec,attempts=tries,
                  approvedSHA=sha(data),approvedSeconds=sec,game=it.key not in v.SCENES and self.cfg['scope']!='check')
        if it.path.exists():
            if not it.stale:raise RuntimeError('An active WAV was added while recording. Close other writers and resume.')
            prev=it.path.with_suffix('.json')
            check(prev.is_file(),'Existing active WAV changed during this run.')
            snap=json.loads(prev.read_bytes())
            if snap.get('source')!=VERSION or (sha(it.path.read_bytes())!=snap.get('sha256') and valid_existing(it.path,it.key)[0]):
                raise RuntimeError('Another take was saved during this job. Stop the other editor before resuming.')
            dest=self.folder/'Replaced'/it.pack/it.key
            put(dest.with_suffix('.wav'),it.path.read_bytes());put(dest.with_suffix('.json'),prev.read_bytes())
        if parts and len(parts)>1:
            for j,(chunk,(role,_)) in enumerate(zip(parts,it.lines),1):
                put(OUT/'Parts'/it.pack/(it.key+'_'+it.stamp[:12]+'_'+str(j)+'_'+role+'.wav'),chunk)
        put(it.path.with_suffix('.json'),as_json(meta))
        put(it.path,data)
        if len(it.lines)==1:self.reuse[it.stamp]=it.path
        self.row(it,'Reused' if shared else 'Generated',sec,warn,tries)
        self.serial_fail=0
    def failed(self,it,error,tries):
        msg=str(error).replace('\n',' ')[:320] or 'Unexpected voice result.'
        print('Flagged',it.pack,it.key,msg,flush=True)
        self.row(it,'Failed',0,msg,tries)
        self.serial_fail+=1
        if self.serial_fail>=12:raise RuntimeError('12 consecutive cues failed. Check the job log. Latest error: '+msg)
    def exchange(self,it):
        # Each turn is rendered separately. The game receives the complete exchange.
        for attempt in range(1,self.cfg['retries']+2):
            parts=[];seeds=[]
            try:
                for role,line in it.lines:
                    chunk,seed=self.infer(role,[line])[0]
                    if isinstance(chunk,str):raise ValueError(chunk)
                    check(len(raw_audio(chunk))>RATE*.09,'Speaker returned a short fragment.')
                    seeds.append(seed);parts.append(chunk)
                data=wav(v.join([raw_audio(b) for b in parts],it.gap))
                self.save(it,data,attempt,seeds,parts)
                return
            except ValueError as exc:msg=str(exc)
        self.failed(it,msg,attempt)
    def singles(self,items):
        left=list(items)
        for attempt in range(1,self.cfg['retries']+2):
            if not left:return
            todo=[]
            for it in left:
                path=self.reuse.get(it.stamp)
                if path and path.exists():
                    try:
                        self.save(it,path.read_bytes(),0,[],shared=True)
                        continue
                    except ValueError:self.reuse.pop(it.stamp,None)
                todo.append(it)
            if not todo:return
            groups=defaultdict(list)
            for it in todo:groups[it.stamp].append(it)
            primary=[a[0] for a in groups.values()]
            reads=[];index=0
            while index<len(primary):
                group=primary[index:index+self.bs];index+=len(group)
                reads+=self.infer(group[0].lines[0][0],[t.lines[0][1] for t in group])
            left=[]
            for siblings,(data,seed) in zip(groups.values(),reads):
                for j,it in enumerate(siblings):
                    try:
                        if isinstance(data,str):raise ValueError(data)
                        self.save(it,data,attempt,[seed],shared=bool(j))
                    except ValueError as exc:
                        if attempt<=self.cfg['retries']:left.append(it)
                        else:self.failed(it,exc,attempt)
    def record(self,items):
        if not items:return
        self.phase='Recording';self.hint='Starting local speech model';self.report(True)
        self.gen_start=time.monotonic()
        # Finish commentary early, then cover the whole league by reading style.
        bins=defaultdict(list)
        for it in items:
            if len(it.lines)>1:bins[(0,it.pack,it.key)].append(it);continue
            role,line=it.lines[0]
            if it.key in v.ALL_NAMES:bins[(2,it.key.rsplit('-',1)[1],role)].append(it)
            else:bins[(1,role,len(line.split())//5)].append(it)
        for key,block in bins.items():
            pos=0
            while pos<len(block):
                self.stop()
                if shutil.disk_usage(ROOT).free<100*1024**2:raise RuntimeError('Less than 100 MB free. Clear disk space and resume.')
                n=1 if key[0]==0 else self.bs
                seg=block[pos:pos+n];pos+=len(seg)
                self.hint=seg[0].key+'   /   '+label(seg[0])
                if key[0]==0:self.exchange(seg[0])
                else:self.singles(seg)
                self.report()
        self.stop()
    def pack(self):
        if not self.cfg['export'] or self.cfg['scope']=='check':return
        counts={p:len(game_audio.library_entries(p)) for p in self.packs}
        if not sum(counts.values()):return
        self.phase='Packing recordings';self.hint='Collecting game audio';self.report(True)
        spec=importlib.util.spec_from_file_location('_hitz_export',BUNDLE/'portable.py')
        mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
        def update(p,i,n):
            self.stop()
            self.export_pct=(sum(counts[r] for r in self.packs[:self.packs.index(p)])+i-1)/sum(counts.values())
            self.hint=v.PACKS[p]+'   /   '+str(i)+' of '+str(n)
            self.report()
        if any(self.stats[t] for t in ('Generated','Reused','Resumed','Protected')):
            excluded={(r[0],r[1]) for r in self.flags if r[3] in ('Failed','Protected issue')}
            self.archive=mod.export(self.packs,update,excluded)
    def reel(self):
        pieces=[];labels=[]
        for p in self.packs:
            pairs=[(a,b) for a,b in self.examples if a==p]
            picks=sorted(pairs,key=lambda pair:TEST_KEYS.index(pair[1]) if pair[1] in TEST_KEYS else 99)
            for pk,k in picks[:24 if self.cfg['scope']=='check' else 8]:
                path=self.examples[(pk,k)]
                try:chunk=raw_audio(path.read_bytes())
                except (OSError,ValueError,wave.Error,EOFError):continue
                pieces.append(chunk);labels.append(p+' / '+k+' / '+str(path.relative_to(ROOT)))
        if not pieces:
            # Empty audio is only a UI placeholder for a paused job with no new material.
            import wave as waveio
            buf=io.BytesIO()
            with waveio.open(buf,'wb') as f:f.setparams((1,2,RATE,0,'NONE','NONE'));f.writeframes(bytes(RATE))
            data=buf.getvalue()
            labels=['No previewable saved audio in this job. See the summary and review list.']
        else:data=wav(v.join(pieces,430))
        put(self.folder/'Listen.wav',data)
        put(self.folder/'Listen_Order.txt',('\n'.join(labels)+'\n').encode())
    def finish(self):
        self.end=True
        header=['Cast','Cue_ID','Player or event','Result','Seconds','Review','Attempts','WAV_path','Script']
        for name,rows in [('All_Cues.csv',self.rows),('Review.csv',self.flags)]:
            put(self.folder/name,csv_bytes([header]+rows))
        self.reel()
        tpl=(BUNDLE/'Comfy'/'listen.html').read_text('utf8')
        safe=json.dumps(self.rows,ensure_ascii=True).replace('<',r'\u003c')
        put(self.folder/'Listen.html',tpl.replace('__JOB_ROWS__',safe).encode())
        if self.phase.startswith('Complete') and self.flags:self.phase='Complete with review items'
        if self.cfg['scope']=='check' and self.reads and self.phase.startswith('Complete'):
            self.hint='Model time for this sample, '+duration(self.model_time)+'. Timing varies across the full set.'
        elif self.archive:self.hint='Saved '+self.archive.name
        elif self.phase.startswith('Complete'):self.hint='See the WAV paths in All_Cues.csv.'
        summary='\n'.join([self.phase,'Processed '+str(len(self.rows))+' of '+str(self.total),
              '   '.join(k+' '+str(n) for k,n in self.stats.items()),'Review '+str(len(self.flags)),self.hint,
              'Job folder '+str(self.folder),'Active voice kit '+str(ROOT)])+'\n'
        put(self.folder/'Summary.txt',summary.encode());self.report(True)
    def start_job(self):
        put(OUT/'current.txt',self.folder.name.encode());self.report(True)
        try:
            items=self.build()
            try:self.record(items)
            finally:self.engine.release()
            self.pack()
            self.phase='Complete'
        except Paused:
            self.phase='Paused';self.hint='Run the same workflow to resume.'
        except Exception as exc:
            self.phase='Stopped';self.hint=str(exc)[:300];raise
        finally:self.finish()

def write_status(job,detail):
    esc=lambda s:html.escape(str(s))
    directory='Jobs/'+job.folder.name+'/'
    refresh='' if job.end else '<meta http-equiv="refresh" content="6">'
    items=[('New recordings',job.stats['Generated']),('Reused reads',job.stats['Reused']),
           ('Already saved',job.stats['Resumed']+job.stats['Protected']),('For review',len(job.flags))]
    chips=''.join('<div class="cell"><strong>'+format(value,',')+'</strong>'+key+'</div>' for key,value in items)
    links=''
    if job.end:
        links+='<section><h2>Listen to the run</h2><audio controls preload="none" src="'+directory+'Listen.wav"></audio><div class="links">'
        links+='<a class="active" href="'+directory+'Listen.html">Browse recordings</a>'
        if job.archive:links+='<a class="active" href="../'+job.archive.name+'">Playback ZIP</a>'
        for name,label in [('Listen_Order.txt','Listening order'),('Review.csv','Review CSV'),('All_Cues.csv','All cues'),('Summary.txt','Summary')]:
            links+='<a href="'+directory+name+'">'+label+'</a>'
        links+='</div></section>'
    cast=' + '.join(v.PACKS[p] for p in job.packs)
    pct=detail['progress']/10
    flags=''
    for p,k,name,_,_,note,_,_,_ in job.flags[-10:][::-1]:
        flags+='<tr><td>'+esc(p)+' / '+esc(k)+'</td><td>'+esc(name)+'</td><td>'+esc(note)+'</td></tr>'
    if flags:flags='<section><h2>Recent review items</h2><table>'+flags+'</table></section>'
    page="""<!doctype html><html lang="en"><head><meta charset="utf-8">"""+refresh+"""<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Hitz • Overnight recording</title><style>
*{box-sizing:border-box}body{background:#0b121a;color:#eef3fa;font:16px/1.5 system-ui;margin:0}main{max-width:1000px;padding:5vw 25px;margin:auto}
header,footer,.spread,.links{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:14px}
header{font-size:15px;font-weight:600;letter-spacing:.4px;border-bottom:1px solid #293747;padding-bottom:20px}
header b{font-size:27px;letter-spacing:-1px;font-weight:950;font-style:italic}em,header span,.percent{color:#b4f861}
h1{font-size:clamp(32px,5vw,54px);line-height:1.1;letter-spacing:-1px;margin:34px 0 12px}h2{font-size:18px;margin:0 0 14px}
p,footer,.cell{color:#a3b7cc}.cell{padding:18px 0;font-size:14px}strong{display:block;color:#fff;font:650 28px/1.4 system-ui}
.percent{font-size:29px;font-weight:700}.cells{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}progress{width:100%;height:13px;appearance:none;border:0;background:#243245;border-radius:8px;overflow:hidden;margin:14px 0}
progress::-webkit-progress-bar{background:#243245}progress::-webkit-progress-value{background:#b4f861}section{padding:20px;background:#121e2c;border:1px solid #26374b;border-radius:13px;margin-top:18px}
.links{justify-content:flex-start}a{text-decoration:none;font-size:14px;font-weight:650;padding:10px 16px;border-radius:8px;color:#e0eeff;background:#283b51}
.active{background:#b4f861;color:#112512}a:hover{filter:brightness(1.15)}audio{width:100%;margin:0 0 14px}table{border-collapse:collapse;width:100%}td{padding:10px;border-top:1px solid #293747;font-size:14px}td:first-child{color:#92c8ff}
footer{font-size:13px;margin:24px 0}p,td,footer{overflow-wrap:anywhere}@media(max-width:650px){.cells{grid-template-columns:1fr 1fr}td{display:block;border:0;padding:4px}tr{border-top:1px solid #293747}}
</style></head><body><main><header><b>HITZ <em>ERAS</em></b><span>OVERNIGHT RECORDING</span></header>"""
    page+=f"""<div class="spread"><h1>{esc(job.phase)}</h1><div class="percent">{pct:.1f}%</div></div>
    <p>{esc(cast)} &nbsp; / &nbsp; {esc(job.hint)}</p>
    <progress value="{detail['progress']}" max="1000"></progress>
    <div class="spread"><b>{len(job.rows):,} / {job.total:,} cues processed</b><span>{esc(detail['eta'])}</span></div>
    <div class="cells">{chips}</div>{links}{flags}
    <footer><span>Updated {time.strftime('%H:%M:%S')} &nbsp; / &nbsp; GPU batch {job.bs} &nbsp; / &nbsp; {esc(job.folder.name)}</span>
    <span>{'Local job report' if job.end else 'Refreshes every 6 seconds'}</span></footer>
    </main></body></html>"""
    try:put(OUT/'Status.html',page.encode())
    except PermissionError:print('Close the status file if it is locked.',flush=True)

if __name__=='__main__':
    folder=Path(sys.argv[1]).resolve()
    try:
        check(folder.parent==(OUT/'Jobs').resolve(),'Invalid job directory.')
        cfg=json.loads((folder/'request.json').read_bytes())
        with session(cfg.get('awake',False)):
            job=Job(folder,cfg)
            job.start_job()
    except Exception as exc:
        traceback.print_exc()
        put(folder/'error.txt',(str(exc) or type(exc).__name__).encode())
        sys.exit(1)
