"""PCM masters to Hitz SpeechMan Xbox ADPCM. All stock bytes remain a prefix."""
from pathlib import Path
import io,struct,hashlib,math,os,shutil,stat,tempfile
from voices import ROOT,PACKS,EVENTS,ALL_NAMES,GAME,check,sha
import voices as _data
PLAYBACK=getattr(_data,'MANIFEST',None)
BANKS=('BaSpeech','announcer')
STEP=(7,8,9,10,11,12,13,14,16,17,19,21,23,25,28,31,34,37,41,45,50,55,60,66,73,80,88,97,107,118,130,143,157,173,190,209,230,253,279,307,337,371,408,449,494,544,598,658,724,796,876,963,1060,1166,1282,1411,1552,1707,1878,2066,2272,2499,2749,3024,3327,3660,4026,4428,4871,5358,5894,6484,7132,7845,8630,9493,10442,11487,12635,13899,15289,16818,18500,20350,22385,24623,27086,29794,32767)
CHANGE=(-1,-1,-1,-1,2,4,6,8)
def game_bank(k):return 'announcer' if k.endswith(('-normal','-goal')) else 'BaSpeech'
def xbox_pcm(pcm):
    import numpy as np
    # A predictor, index and 63 low-nibble-first deltas. One unused high nibble.
    count=len(pcm);nblocks=math.ceil(count/2048)*32
    samples=np.pad(pcm,(0,nblocks*64-count)).tolist()
    coded=bytearray(36*nblocks);idx=0
    for j in range(nblocks):
        start=j*64;at=j*36;pred=samples[start]
        struct.pack_into('<hBB',coded,at,pred,idx,0)
        for t in range(63):
            d=samples[start+t+1]-pred
            step=STEP[idx]
            v=min(7,abs(d)*4//step)
            change=(step>>3)+((step>>2) if v&1 else 0)+((step>>1) if v&2 else 0)+(step if v&4 else 0)
            pred=max(-32768,min(32767,pred+(-change if d<0 else change)))
            idx=min(88,max(0,idx+CHANGE[v]))
            coded[at+4+t//2]|=(v+(8 if d<0 else 0))<<(4*(t&1))
    return struct.pack('<4sI8sIHHIIHHHH4sII4sI',b'RIFF',len(coded)+52,b'WAVEfmt ',20,105,1,22050,12403,36,4,2,64,b'fact',4,count,b'data',len(coded))+coded

def read_pcm(path):
    import wave
    import numpy as np
    try:
        with wave.open(str(path),'rb') as wf:
            if wf.getsampwidth()==2:
                rate,c,n=wf.getframerate(),wf.getnchannels(),wf.getnframes()
                check(c in (1,2) and 8000<=rate<=96000 and .09<=n/rate<=15.45,'Invalid WAV duration or channels.')
                pcm=np.frombuffer(wf.readframes(n),dtype='<i2').astype('float32').reshape(-1,c)/32768
                check(len(pcm)==n,'Truncated WAV.')
                return pcm.mean(axis=1),rate
    except wave.Error:pass
    import soundfile as sf
    details=sf.info(str(path))
    check(details.channels in (1,2) and 8000<=details.samplerate<=96000 and details.format in ('WAV','WAVEX'),'Use a mono or stereo WAV.')
    check(.09<=details.duration<=15.45,'Use a take between 90 milliseconds and 15.45 seconds.')
    x,rate=sf.read(str(path),always_2d=True,dtype='float32')
    return x.mean(axis=1),rate
def encode(path,k):
    return convert(*read_pcm(path),k)
def convert(x,rate,k):
    import numpy as np
    from scipy.signal import resample_poly
    # A DC offset can look loud, and resampling a flat signal creates edge clicks.
    check(x.size and np.all(np.isfinite(x)),'Silent or invalid signal.')
    x=x-np.mean(x)
    denom=math.gcd(22050,rate)
    if rate!=22050:x=resample_poly(x,22050//denom,rate//denom)
    check(np.all(np.isfinite(x)) and np.max(abs(x))>.001,'Silent or invalid signal.')
    x*=min(1.,.974/(float(np.max(abs(x)))+1e-9))
    x[:44]*=np.linspace(0,1,44);x[-44:]*=np.linspace(1,0,44)
    secs=len(x)/22050
    if k in EVENTS:
        t=EVENTS[k]['seconds']
        if secs>max(t+.36,t*1.13):print(f'Timing check: {k} takes {secs:.2f}s. Old cue {t:.2f}s. Play-test for overlap.')
        check(secs<=max(t+1.5,t*1.50),'Too long for this event. Shorten the line or trim silence.')
    else:
        check(secs<=(3.2 if game_bank(k)=='announcer' else 2.2),'Name too long. Trim the sentence to the name.')
    out=xbox_pcm(np.rint(np.clip(x,-1,1)*32767).astype(np.int16))
    check(len(out)<200000 and (len(out)-60)%1152==0,'Audio too long for this bank.')
    return out

def library_entries(pack):
    check(pack in PACKS,'Unknown voice pack.')
    folder=ROOT/'GamePacks'/pack
    return sorted((p.stem,p) for p in folder.glob('*.wav') if p.stem in GAME and p.is_file() and not p.is_symlink())

def compile_calls(pack,media,verify,lookup=None):
    entries=library_entries(pack);out={b:bytearray() for b in BANKS}
    events={};players={};errors=[]
    if PLAYBACK is not None:
        expected={key.split('/',1)[1] for key in PLAYBACK['audio'] if key.startswith(pack+'/')}
        for k in sorted(expected.difference(k for k,_ in entries)):
            errors.append((k,'Missing WAV. Extract your playback ZIP again.'))
    for k,p in entries:
        b=game_bank(k)
        try:
            digest=sha(p.read_bytes())
            cache=ROOT/'Cache'/'adpcm1'/(k+'_'+digest+'.bin')
            if PLAYBACK is not None:
                row=PLAYBACK['audio'].get(pack+'/'+k)
                check(row and row['pcm']==digest and cache.is_file(),'Re-export this WAV with Pack_For_Play.cmd.')
                wave=cache.read_bytes()
                check(sha(wave)==row['encoded'],'Encoded audio changed. Extract your playback ZIP again.')
            elif cache.is_file():wave=cache.read_bytes()
            else:
                from voices import atomic
                try:wave=encode(p,k)
                except ImportError as exc:raise ValueError("Re-export this WAV on the voice PC using Pack_For_Play.cmd.") from exc
                verify(wave);atomic(cache,wave)
            verify(wave)
            base=media[b]['length']
            pos=base+len(out[b]);entry=(pos,len(wave))
            check(pos%2048==0 and pos+len(wave)<2**31 and len(wave)<200000,'Unsupported bank size.')
            if k in EVENTS:
                if lookup is not None:verify_entry(lookup,k)
                events[k]=entry
            else:
                check(k in media[b]['index'],'Player call does not match this version.')
                players[k]=entry
            out[b].extend(wave);out[b].extend(bytes((-len(wave))%2048))
        except (OSError,ValueError,RuntimeError,AssertionError,EOFError) as e:errors.append((k,str(e)))
    for k,v in errors:print('Skipped',k,v)
    check(events or players,'No playable local calls found. Make the pilot first.')
    print('Mapped',len(events),'situations and',len(players),'name calls. Skipped',len(errors),flush=True)
    return out,events,players

def verify_entry(hdr,k):
    e=EVENTS[k];at=e['header']
    check(0<=at and at+12<=112564,'Unexpected speech header address.')
    check(struct.unpack_from('<III',hdr,at)==(e['offset'],e['size'],0xcdcd003c),'Original event does not match '+k)
def event_header(hdr,events):
    out=bytearray(hdr)
    for k,(pos,n) in events.items():
        verify_entry(hdr,k)
        struct.pack_into('<II',out,EVENTS[k]['header'],pos,n)
    return bytes(out)

def digest_prefix(file,count):
    h=hashlib.sha256()
    with file.open('rb') as f:
        while count:
            b=f.read(min(2**20,count));check(len(b)>0,'Short file.');h.update(b);count-=len(b)
    return h.hexdigest()
def rewrite_suffix(path,media,suffix):
    # Only called for the dedicated copy. Read and validate the original prefix before atomic replacement.
    n=media['length']
    with tempfile.TemporaryDirectory(dir=path.parent,prefix='.booth-') as d:
        stage=Path(d)/'new.dat';h=hashlib.sha256()
        with stage.open('xb') as dst,path.open('rb') as src:
            left=n
            while left:
                buf=src.read(min(2**20,left));check(bool(buf),'Short audio prefix.')
                dst.write(buf);h.update(buf);left-=len(buf)
            check(h.hexdigest()==media['full'],'Original Eras bank has changed. Incomplete audio prefix.')
            h.update(suffix);dst.write(suffix)
        check(stage.stat().st_size==n+len(suffix) and digest_prefix(stage,n+len(suffix))==h.hexdigest(),'Failed verification after writing audio.')
        os.replace(stage,path)
