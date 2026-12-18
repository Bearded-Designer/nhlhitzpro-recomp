"""Voice line catalog, local-only model rendering and caching."""
from pathlib import Path
import array, gc, hashlib, io, json, os, random, secrets, sys, time, wave
ROOT=Path(__file__).resolve().parent
def read(name):
    return json.loads((ROOT/name).read_text(encoding="utf8"))
def sha(b):return hashlib.sha256(b).hexdigest()
def atomic(p,data):
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.parent/("."+p.name+"."+secrets.token_hex(6))
    try:
        tmp.write_bytes(data)
        os.replace(tmp,p)
    finally:tmp.unlink(missing_ok=True)
def as_json(obj):return json.dumps(obj,indent=2,ensure_ascii=False).encode()
EVENTS=read('Events.json')
PLAYERS=read('Players.json')
SCENES=read('Scenes.json')
REFS=read('References/index.json')
FACET=dict(name='flow',by='flow',to='flow',now='flow',by2='rush',up='rush',full='intro',normal='pa',goal='home')
PACKS={'hitz':'Hitz reference','box':'The Penalty Box'}
REPOS={'base':'Qwen/Qwen3-TTS-12Hz-1.7B-Base','voice_design':'Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign'}
TALENT=read('Cast_Designs.json')
if set(TALENT)!={'len','gus'}:raise ValueError('Keep both role IDs in Cast_Designs.json.')
STYLES={**{k:v['title'] for k,v in REFS.items()},**{k:v['title'] for k,v in TALENT.items()}}
ALL_NAMES={p+'-'+s for p in PLAYERS for s in FACET}
GAME=set(EVENTS)|ALL_NAMES
OPENING=['react-0130','EDM-00-up','react-1506','react-1510','EDM-00-goal']
RATE=24000

def check(ok,reason):
    if not ok:raise ValueError(reason)

def address(pack,k):
    check(pack in PACKS,'Select an announcer pack.')
    if k in EVENTS:return EVENTS[k][pack]
    if k in SCENES:
        s=SCENES[k];v=s['voice']
        if pack=='box' and v not in ('pa','home'):
            v='gus' if v in ('explain','laugh','groan') else 'len'
        return [[v,s['line']]]
    if k in ALL_NAMES:
        slot,style=k.rsplit('-',1);v=FACET[style]
        if pack=='box' and v not in ('pa','home'):v='len'
        return [[v,PLAYERS[slot]['calls'][style]]]
    raise ValueError("Unknown line.")

def spec(pack,k,lines=None,gap=175,slot="A",mode="full"):
    original=address(pack,k)
    if lines is None:lines=original
    check(isinstance(lines,list) and 1<=len(lines)<=4,'Use one to four reads.')
    fixed=[]
    for row in lines:
        check(isinstance(row,list) and len(row)==2,'Malformed line.')
        who,words=row
        check(isinstance(who,str) and who in STYLES and isinstance(words,str) and 0<len(words.strip())<=280,'Check the words or voice.')
        fixed.append([who,' '.join(words.split())])
    check(type(gap)==int and 50<=gap<=950 and slot in ('A','B') and mode in ('full','tone'),'Invalid settings.')
    return dict(pack=pack,id=k,lines=fixed,gap=gap,slot=slot,mode=mode)

def offline():
    for key in ('HF_HUB_OFFLINE','HF_HUB_DISABLE_TELEMETRY','HF_HUB_DISABLE_IMPLICIT_TOKEN','TRANSFORMERS_OFFLINE','DO_NOT_TRACK'):
        os.environ[key]='1'
    os.environ.update(TOKENIZERS_PARALLELISM='false',GRADIO_ANALYTICS_ENABLED='False')
def weights(kind):return ROOT/'Models'/kind
def verify(kind):
    folder=weights(kind)
    for suffix in ('config.json','speech_tokenizer/config.json','generation_config.json','vocab.json','merges.txt','tokenizer_config.json'):
        check((folder/suffix).is_file(),f'Missing {kind}/{suffix}. Run Setup_4090.cmd.')
    c=json.loads((folder/'config.json').read_text('utf8'))
    check(c.get('tts_model_type')==kind and c.get('tts_model_size')=='1b7','Unexpected model type.')
    for where in (folder,folder/'speech_tokenizer'):
        check(sum(f.stat().st_size for f in where.glob('*.safetensors'))>10000000,'Missing weights. Rerun Setup_4090.cmd.')
def raw_audio(blob):
    import numpy as np
    with wave.open(io.BytesIO(blob)) as f:
        check(f.getnchannels()==1 and f.getsampwidth()==2 and f.getframerate()==RATE,'Expected a mono 24 kHz PCM16 WAV.')
        frames=f.getnframes()
        data=f.readframes(frames)
        check(len(data)==frames*2,'Truncated WAV.')
        return np.frombuffer(data,dtype='<i2').astype(np.float32)/32768
def wav(x):
    import numpy as np
    x=np.asarray(x,dtype='float32').reshape(-1)
    check(len(x)>RATE*.05 and np.isfinite(x).all() and np.max(abs(x))>.00025,'Empty or corrupt audio. Generate another take.')
    buf=io.BytesIO()
    with wave.open(buf,'wb') as w:
        w.setparams((1,2,RATE,0,'NONE','NONE'))
        w.writeframes(np.rint(np.clip(x,-1,1)*32767).astype('<i2').tobytes())
    return buf.getvalue()
def clean(samples,sr):
    import numpy as np
    x=np.asarray(samples,dtype=np.float32).reshape(-1)
    check(int(sr)==RATE and RATE*.05<len(x)<RATE*35 and np.all(np.isfinite(x)),'Unexpected model output. Try a shorter line.')
    peak=float(np.max(abs(x)));check(peak>.001,'Silent generation. Try another read.')
    ix=np.flatnonzero(abs(x)>max(.001,peak*.009))
    x=x[max(0,ix[0]-int(.038*RATE)):ix[-1]+int(.095*RATE)].copy()
    x-=x.mean()
    n=min(96,len(x)//3);x[:n]*=np.linspace(0,1,n);x[-n:]*=np.linspace(1,0,n)
    x*=min(7,.89/(float(np.max(abs(x)))+.00001),.123/(float(np.sqrt(np.mean(x*x)))+.00001))
    return x
def join(pieces,gap):
    import numpy as np
    data=[]
    for x in pieces:
        if data:data.append(np.zeros(round(RATE*gap/1000),dtype='float32'))
        data.append(x)
    return np.concatenate(data)

def reference(tag):
    check(tag in STYLES,'Unknown voice.')
    if tag in REFS:
        b=(ROOT/'References'/(tag+'.wav')).read_bytes()
        check(sha(b)==REFS[tag]['sha256'],'Reference check failed. Restore the original References folder.')
        return b,REFS[tag]['words']
    p=ROOT/'Cast'/(tag+'.wav')
    check(p.is_file(),'Generate the Penalty Box pilot first to create both original character voices.')
    memo=p.with_suffix('.json')
    if not memo.exists():raise ValueError('Cast transcript missing. Move the Cast folder aside and regenerate.')
    text=json.loads(memo.read_text(encoding='utf8'))['words']
    return p.read_bytes(),text

class Renderer:
    def __init__(self):
        offline();self.net=None;self.kind=None;self.cache={}
    def load(self,kind):
        if self.kind==kind and self.net is not None:return
        verify(kind)
        import torch
        from qwen_tts import Qwen3TTSModel
        check(torch.cuda.is_available(),'CUDA is unavailable. Check the NVIDIA driver and run Setup_4090.cmd.')
        if self.net is not None:
            self.cache.clear();self.net=None;self.kind=None;gc.collect();torch.cuda.empty_cache()
        print('Loading',kind,'on',torch.cuda.get_device_name(0),flush=True)
        self.net=Qwen3TTSModel.from_pretrained(str(weights(kind)),device_map='cuda:0',
                dtype=torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16,
                attn_implementation='sdpa',local_files_only=True)
        self.kind=kind
    def design(self):
        import torch
        for tag,v in TALENT.items():
            target=ROOT/'Cast'/(tag+'.wav')
            if target.is_file():continue
            self.load('voice_design')
            print('Casting',v['title'],flush=True)
            torch.manual_seed(v['seed'])
            with torch.inference_mode():
                ys,sr=self.net.generate_voice_design(text=v['words'],instruct=v['style'],language='English',max_new_tokens=310)
            y=clean(ys[0],sr)
            check(2*RATE<len(y)<22*RATE,'An actor read was too short or too long. Retry casting.')
            atomic(target.with_suffix('.json'),as_json(v));atomic(target,wav(y))
    def say(self,who,text,mode,seed):
        import torch
        if who in TALENT:self.design()
        self.load('base')
        short=mode=='tone'
        key=(who,mode)
        if key not in self.cache:
            audio,words=reference(who)
            self.cache[key]=self.net.create_voice_clone_prompt(ref_audio=(raw_audio(audio),RATE),
                          ref_text=None if short else words,x_vector_only_mode=short)
        torch.manual_seed(seed)
        with torch.inference_mode():
            ys,sr=self.net.generate_voice_clone(text=text,language='English',voice_clone_prompt=self.cache[key],
                          non_streaming_mode=True,do_sample=True,temperature=.86,top_k=45,
                          max_new_tokens=min(405,max(65,35+len(text.split())*10)))
        return clean(ys[0],sr)
    def render(self,request):
        cfg=spec(**{('k' if k=='id' else k):v for k,v in request.items()})
        seed=secrets.randbits(30)
        key=f"{cfg['id']}_{cfg['slot']}_{time.strftime('%Y%m%d-%H%M%S')}_{seed:08x}"
        folder=ROOT/'Takes'/cfg['pack']
        chunks=[]
        if any(w in TALENT for w,_ in cfg['lines']):self.design()
        for i,(w,text) in enumerate(cfg['lines']):
            print(cfg['pack'],cfg['id'],i+1,'/',len(cfg['lines']),w,flush=True)
            x=self.say(w,text,cfg['mode'],seed+i)
            if len(cfg['lines'])>1:atomic(folder/'Stems'/f'{key}_{i+1}_{w}.wav',wav(x))
            chunks.append(x)
        mix=join(chunks,cfg['gap']);data=wav(mix)
        meta=dict(**cfg,seed=seed,synthetic=True,seconds=round(len(mix)/RATE,4),sha256=sha(data))
        atomic(folder/(key+'.wav'),data);atomic(folder/(key+'.json'),as_json(meta))
        return key,data,meta

def approve(pack,k,key,begin=0,end=None):
    import re
    check(k in GAME and pack in PACKS,'Only mapped event and roster calls can go into the game.')
    check(isinstance(key,str) and re.fullmatch(re.escape(k)+r'_[AB]_\d{8}-\d{6}_[a-f0-9]{8}',key),'Invalid take.')
    p=ROOT/'Takes'/pack/(key+'.wav')
    blob=p.read_bytes();meta=json.loads(p.with_suffix('.json').read_text('utf8'))
    check(meta['id']==k and meta['pack']==pack and sha(blob)==meta['sha256'],'Take metadata does not match.')
    y=raw_audio(blob)
    if end is None:end=len(y)
    check(type(begin)==type(end)==int and 0<=begin<end<=len(y) and end-begin>=int(.09*RATE),'Check the trim points.')
    selected=y[begin:end].copy()
    if begin or end!=len(y):
        import numpy as np
        selected[:84]*=np.linspace(0,1,84);selected[-84:]*=np.linspace(1,0,84)
    data=wav(selected)
    target=ROOT/'GamePacks'/pack/(k+'.wav')
    atomic(target,data)
    atomic(target.with_suffix('.json'),as_json(dict(meta,source=key,startSample=begin,endSample=end,
          approvedSHA=sha(data),approvedSeconds=round(len(selected)/RATE,4))))
    return target
