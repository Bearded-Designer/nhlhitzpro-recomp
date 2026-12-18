"""One isolated local speech job. The process exits to release GPU memory for ComfyUI."""
import hashlib, json, os, re, secrets, sys, time, traceback
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=Path(json.loads((HERE/'hitz-local.json').read_bytes())['kit']).resolve()
sys.path.insert(0,str(ROOT))
import voices as v
from voices import check, atomic, as_json, sha, RATE, raw_audio, wav
if v.ROOT!=ROOT:raise RuntimeError('Incorrect Hitz kit.')
v.offline()
CACHE=ROOT/'Cache'/'ComfyV1'
OPTIONS=ROOT/'Cast'/'Options'
TAGS=set(v.STYLES)
def fingerprint(obj):
    return sha(json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode())
def string(s,n):
    check(isinstance(s,str) and 0<len(s.strip())<=n,'Check the length of the dialogue or voice direction.')
    return ' '.join(s.split())
def bounded(n,lo,hi):
    check(type(n)==int and lo<=n<=hi,'An audio control is out of range.');return n
def parse(req):
    a=req['script'];pack=a['pack'];k=a['id'];script=a['script']
    check(isinstance(k,str) and k in v.GAME and pack in v.PACKS,'Choose a mapped situation or player.')
    check(isinstance(script,str) and len(script)<=1400,'Use one to four short lines.')
    lines=v.address(pack,k)
    if script.strip():
        if k in v.ALL_NAMES:
            lines=[[lines[0][0],string(script,140)]]
        else:
            rows=[]
            for s in script.splitlines():
                if not s.strip():continue
                m=re.fullmatch(r'\s*([A-Za-z]+)\s*[|:]\s*(.+?)\s*',s)
                if m:
                    role=m[1].lower()
                    check(role in TAGS,'Unknown speaker. Use Len, Gus, '+', '.join(v.REFS)+'.')
                    rows.append([role,string(m[2],280)])
                else:
                    check(len(script.strip().splitlines())==1,'Use one speaker per line. Example: Len | What a save!')
                    rows.append([lines[0][0],string(s,280)])
            lines=rows
    actors={}
    check(isinstance(a['actors'],dict),'Bad actor inputs.')
    for role,prof in a['actors'].items():
        check(role in ('len','gus') and pack=='box','Use The Penalty Box when connecting custom actors.')
        check(any(w==role for w,_ in lines),'The connected '+role+' actor has no line in this cue. Disconnect it or add a line.')
        actors[role]={'style':string(prof['style'],750),'words':string(prof['words'],280),
                      'seed':bounded(prof['seed'],1,9999999),'title':v.TALENT[role]['title']}
    cfg=v.spec(pack,k,lines=lines,gap=req['gap'],mode=a['mode'])
    cfg.update(take=bounded(a['take'],1,999999),actors=actors,
               head=bounded(req['head'],0,15000),tail=bounded(req['tail'],0,15000))
    check(req['action'] in ('audition','game','keep'),'Invalid destination.')
    if req['action']=='keep':check(actors,'Connect a Design a voice node, or select Use in game.')
    return cfg

class LocalVoice(v.Renderer):
    def build_actor(self,profile):
        import torch
        self.load('voice_design')
        torch.manual_seed(profile['seed'])
        with torch.inference_mode():
            ys,sr=self.net.generate_voice_design(text=profile['words'],instruct=profile['style'],
                                                 language='English',max_new_tokens=310)
        x=v.clean(ys[0],sr)
        check(2*RATE<len(x)<22*RATE,'Adjust the audition line to a clear sentence of 5 to 10 seconds.')
        return wav(x)
    def read_line(self,ref,words,mode,seed):
        import torch
        self.load('base')
        short=mode=='tone'
        key=(ref['sha'],mode)
        if key not in self.cache:
            self.cache[key]=self.net.create_voice_clone_prompt(
                ref_audio=(raw_audio(ref['raw']),RATE),ref_text=None if short else ref['words'],
                x_vector_only_mode=short)
        torch.manual_seed(seed)
        with torch.inference_mode():
            ys,sr=self.net.generate_voice_clone(text=words,language='English',voice_clone_prompt=self.cache[key],
                non_streaming_mode=True,do_sample=True,temperature=.86,top_k=45,
                max_new_tokens=min(405,max(65,35+len(words.split())*10)))
        return wav(v.clean(ys[0],sr))

def reference(engine,role,profile,can_create):
    if role in v.REFS:
        raw,words=v.reference(role)
    else:
        # New custom auditions stay in Options until the user explicitly keeps a cast.
        if profile is None:
            path=ROOT/'Cast'/(role+'.wav');cfg=v.TALENT[role]
        else:
            path=OPTIONS/(fingerprint(profile)+'.wav');cfg=profile
        memo=path.with_suffix('.json')
        if not path.exists():
            check(can_create,'Run Audition only first to make the actor.')
            print('Casting',role,flush=True)
            raw=engine.build_actor(cfg)
            atomic(memo,as_json(dict(cfg,sha256=sha(raw))));atomic(path,raw)
        check(memo.exists(),'Actor transcript missing. Restore the Cast folder.')
        raw=path.read_bytes();meta=json.loads(memo.read_bytes());words=meta['words']
        check(meta.get('sha256',sha(raw))==sha(raw),'Actor audio changed. Restore the voice and transcript together.')
    raw_audio(raw)
    return {'raw':raw,'words':words,'sha':fingerprint([sha(raw),words])}

def new_key(k):
    return f"{k}_A_{time.strftime('%Y%m%d-%H%M%S')}_{secrets.token_hex(4)}"
def mix(engine,cfg,refs):
    import numpy as np
    pieces=[];seeds=[];stems=[]
    k=cfg['id'];key=new_key(k);folder=ROOT/'Takes'/cfg['pack']
    for i,(role,words) in enumerate(cfg['lines']):
        ref=refs[role]
        ident=fingerprint(['line-v1',ref['sha'],words,cfg['mode'],cfg['take']])
        path=CACHE/'Lines'/(ident+'.wav')
        seed=int(ident[:8],16) % (2**31-1);seeds.append(seed)
        if path.is_file():
            raw=path.read_bytes()
            check(sha(raw)==path.with_suffix('.sha').read_text(encoding='ascii'),'Cached line changed. Move Cache/ComfyV1 aside and rerun.')
        else:
            print('Voicing',k,role,i+1,'of',len(cfg['lines']),flush=True)
            raw=engine.read_line(ref,words,cfg['mode'],seed)
            atomic(path.with_suffix('.sha'),sha(raw).encode());atomic(path,raw)
        if len(cfg['lines'])>1:stems.append((folder/'Stems'/f'{key}_{i+1}_{role}.wav',raw))
        pieces.append(raw_audio(raw))
    pcm=v.join(pieces,cfg['gap'])
    a=cfg['head']*24;b=len(pcm)-cfg['tail']*24
    check(b-a>=int(.09*RATE),'The trim removed too much. Leave at least 90 ms.')
    y=pcm[a:b].copy()
    if a>0:y[:84]*=np.linspace(0,1,84)
    if b<len(pcm):y[-84:]*=np.linspace(1,0,84)
    raw=wav(y);meta=dict(cfg,source='ComfyUI',seeds=seeds,synthetic=True,
        seconds=round(len(y)/RATE,4),sha256=sha(raw),referenceHashes={r:d['sha'] for r,d in refs.items()})
    for p,data in stems:atomic(p,data)
    atomic(folder/(key+'.json'),as_json(meta));atomic(folder/(key+'.wav'),raw)
    return key,raw,meta
def backup_write(pairs):
    """Preserve old files on intentional replacements and roll back incomplete changes."""
    pairs=[(p,d) for p,d in pairs if not p.exists() or p.read_bytes()!=d]
    old={p:p.read_bytes() if p.exists() else None for p,_ in pairs}
    stash=ROOT/'Backups'/'Comfy'/(time.strftime('%Y%m%d-%H%M%S')+'_'+secrets.token_hex(3))
    for p,data in old.items():
        if data is not None:atomic(stash/p.relative_to(ROOT),data)
    try:
        for p,d in pairs:atomic(p,d)
    except BaseException:
        for p,data in old.items():
            if data is None:p.unlink(missing_ok=True)
            else:atomic(p,data)
        raise
def run(req,engine=None):
    cfg=parse(req);a=req['action'];engine=engine or LocalVoice()
    refs={r:reference(engine,r,cfg['actors'].get(r),a=='audition') for r in dict.fromkeys(w for w,_ in cfg['lines'])}
    sig=fingerprint([cfg,{r:d['sha'] for r,d in refs.items()}])
    pointer=CACHE/'Auditions'/(sig+'.json')
    k=cfg['id'];pack=cfg['pack'];folder=ROOT/'Takes'/pack
    if pointer.exists():
        q=json.loads(pointer.read_bytes());key=q['key']
        check(re.fullmatch(re.escape(k)+r'_A_\d{8}-\d{6}_[a-f0-9]{8}',key),'Invalid take ID.')
        p=folder/(key+'.wav')
        if not p.is_file() or not p.with_suffix('.json').is_file():
            check(a=='audition','Missing saved take. Switch back to Audition only first.')
            pointer.unlink()
    if pointer.exists():
        raw=p.read_bytes();meta=json.loads(p.with_suffix('.json').read_bytes())
        check(q['sha']==sha(raw)==meta['sha256'] and meta['id']==k and meta['pack']==pack,
              'The audition file changed. Move Cache/ComfyV1/Auditions aside and audition again.')
    else:
        check(a=='audition','Switch destination to Audition only and run the edited take once before saving it.')
        key,raw,meta=mix(engine,cfg,refs)
        atomic(pointer,as_json(dict(key=key,sha=sha(raw))))
    print('Take',key,meta['seconds'],'s',flush=True)
    if a!='audition':
        import game_audio
        # Validate game timing and the actual encoding before touching a current file.
        try:game_audio.encode(folder/(key+'.wav'),k)
        except ValueError as exc:raise ValueError(str(exc)+' Switch to Audition only and adjust the text or trim.') from exc
        target=ROOT/'GamePacks'/pack/(k+'.wav')
        ready=dict(meta,source=key,startSample=0,endSample=len(raw_audio(raw)),approvedSHA=sha(raw),approvedSeconds=meta['seconds'])
        pairs=[(target,raw),(target.with_suffix('.json'),as_json(ready))]
        if a=='keep':
            for r,prof in cfg['actors'].items():
                cast=ROOT/'Cast'/(r+'.wav');data=refs[r]['raw']
                pairs.extend([(cast,data),(cast.with_suffix('.json'),as_json(dict(prof,sha256=sha(data))))])
        backup_write(pairs)
        print('Active WAV:',target,flush=True)
    return raw
if __name__=='__main__':
    inp=Path(sys.argv[1])
    try:
        if inp.stat().st_size>40000:raise ValueError('Job too large.')
        job=json.loads(inp.read_bytes())
        atomic(inp.with_name('out.wav'),run(job))
    except Exception as exc:
        traceback.print_exc()
        atomic(inp.with_name('error.txt'),(str(exc) or type(exc).__name__).encode('utf8'))
        sys.exit(1)
