"""Hitz announcer nodes. Run speech synthesis in the existing voice kit's own interpreter."""
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import wave

HERE=Path(__file__).resolve().parent
INFO=json.loads((HERE/'hitz-local.json').read_bytes())
ROOT=Path(INFO['kit'])
def catalog(rel):
    return json.loads((ROOT/rel).read_bytes())
EVENTS=catalog('Events.json')
PLAYERS=catalog('Players.json')
REFS=catalog('References/index.json')
SLOTS={f"{k}  /  {v['title']}  /  {v['seconds']:.1f} s":k for k,v in EVENTS.items()}
PEOPLE={f"{k}  /  {v['info'][0]} {v['info'][1]}  /  #{v['info'][2]}":k for k,v in sorted(PLAYERS.items())}
READS={'Play by play':'name','Excited last name':'up','Pass to':'to','Now':'now','By':'by',
       'By with emphasis':'by2','Full name':'full','Arena name':'normal','Arena goal':'goal'}
CASTS={'The Penalty Box':'box','Hitz reference':'hitz'}
DELIVERY={'Voice + delivery':'full','Voice only':'tone'}
ACTIONS={'Audition only':'audition','Use in game':'game',
         'Use in game + keep designed voices for future batches':'keep'}
REF_NAMES={f"{k}  /  {v['title']}":k for k,v in REFS.items()}
LOCK=threading.Lock()
CAT='Hitz / Announcers'
def drop(names,key=None):
    choices=list(names)
    return (choices,{'default':next((x for x in choices if names[x]==key),choices[0])})
def num(value,low,high):
    return ('INT',{'default':value,'min':low,'max':high,'step':1})
def text(value='',many=True):
    return ('STRING',{'default':value,'multiline':many,'dynamicPrompts':False})
def as_audio(raw):
    import numpy as np
    import torch
    with wave.open(io.BytesIO(raw),'rb') as w:
        if (w.getnchannels(),w.getsampwidth(),w.getframerate())!=(1,2,24000):
            raise ValueError('Hitz audio must be mono PCM16 at 24 kHz.')
        samples=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(np.float32)/32768
    return {'waveform':torch.from_numpy(samples).reshape(1,1,-1),'sample_rate':24000}

def render(req):
    exe=ROOT/'.venv'/'Scripts'/'python.exe'
    if not exe.is_file():
        raise RuntimeError('Run Setup_4090.cmd in '+str(ROOT)+' or reconnect Install_ComfyUI.cmd to the existing voice kit.')
    # JSON is data only. No command, path or model repository comes from the graph.
    env={k:v for k,v in os.environ.items() if k.upper() not in
         ('PYTHONHOME','PYTHONPATH','VIRTUAL_ENV','PYTHONEXECUTABLE','__PYVENV_LAUNCHER__')}
    env.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',GRADIO_ANALYTICS_ENABLED='False',HF_HUB_DISABLE_TELEMETRY='1')
    with LOCK,tempfile.TemporaryDirectory(prefix='HitzSound_') as td:
        inp=Path(td)/'in.json'
        inp.write_text(json.dumps(req,ensure_ascii=False),encoding='utf8')
        print('[Hitz] Making local audio. First runs load Qwen in the voice kit.',flush=True)
        cmd=[str(exe),'-I','-X','utf8','-u',str(HERE/'worker.py'),str(inp)]
        try:
            ret=subprocess.run(cmd,cwd=ROOT,env=env,stdin=subprocess.DEVNULL,timeout=1200,
                               creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError('Voice generation timed out after 20 minutes. Check available GPU memory.') from exc
        error=Path(td)/'error.txt'
        if error.is_file():raise RuntimeError(error.read_text(encoding='utf8'))
        out=Path(td)/'out.wav'
        if ret.returncode or not out.is_file():
            raise RuntimeError('The Hitz process stopped. Check the ComfyUI console and test Setup_4090.cmd in '+str(ROOT))
        return as_audio(out.read_bytes())

class Reference:
    CATEGORY=CAT
    RETURN_TYPES=('AUDIO',)
    RETURN_NAMES=('source',)
    FUNCTION='listen'
    DESCRIPTION='Play a supplied Hitz recording. No speech model or GPU is used by this node.'
    @classmethod
    def INPUT_TYPES(cls):return {'required':{'recording':drop(REF_NAMES,'finish')}}
    def listen(self,recording):
        tag=REF_NAMES[recording]
        src=(ROOT/'References'/(tag+'.wav')).read_bytes()
        if hashlib.sha256(src).hexdigest()!=REFS[tag]['sha256']:raise ValueError('Restore the supplied reference WAV.')
        return (as_audio(src),)

class Profile:
    CATEGORY=CAT
    RETURN_TYPES=('HITZ_ACTOR',)
    RETURN_NAMES=('actor',)
    FUNCTION='profile'
    DESCRIPTION='Describe an original actor and give them a clean sample line. Change casting_number to audition a different voice.'
    @classmethod
    def INPUT_TYPES(cls):return {'required':{
        'voice_direction':text('Older male sports commentator. Fast, precise, dry delivery, clean radio mic.'),
        'audition_line':text('Watch the play at the blue line. The puck gets there first for a change.'),
        'casting_number':num(31,1,9999999)}}
    def profile(self,voice_direction,audition_line,casting_number):
        return ({'style':voice_direction,'words':audition_line,'seed':casting_number},)

class Banter:
    CATEGORY=CAT
    RETURN_TYPES=('HITZ_SCRIPT',)
    RETURN_NAMES=('script',)
    FUNCTION='build'
    DESCRIPTION='Blank dialogue uses the selected event script. Otherwise write up to four lines, one per speaker, such as Len | What a save!'
    @classmethod
    def INPUT_TYPES(cls):return {'required':{
        'cast':drop(CASTS,'box'),'situation':drop(SLOTS,'react-1506'),
        'dialogue':text(),'take_number':num(1,1,999999),
        'delivery':drop(DELIVERY,'full')},
        'optional':{'len_voice':('HITZ_ACTOR',),'gus_voice':('HITZ_ACTOR',)}}
    def build(self,cast,situation,dialogue,take_number,delivery,len_voice=None,gus_voice=None):
        profiles={k:v for k,v in [('len',len_voice),('gus',gus_voice)] if v is not None}
        return ({'pack':CASTS[cast],'id':SLOTS[situation],'script':dialogue,'take':take_number,
                 'mode':DELIVERY[delivery],'actors':profiles},)

class Roster:
    CATEGORY=CAT
    RETURN_TYPES=('HITZ_SCRIPT',)
    RETURN_NAMES=('script',)
    FUNCTION='build'
    DESCRIPTION='The override replaces the entire spoken read, including words like To. It never edits the roster.'
    @classmethod
    def INPUT_TYPES(cls):return {'required':{
        'cast':drop(CASTS,'hitz'),'player':drop(PEOPLE,'EDM-00'),'call':drop(READS,'up'),
        'spoken_override':text('',False),'take_number':num(1,1,999999),'delivery':drop(DELIVERY,'full')},
        'optional':{'len_voice':('HITZ_ACTOR',)}}
    def build(self,cast,player,call,spoken_override,take_number,delivery,len_voice=None):
        return ({'pack':CASTS[cast],'id':PEOPLE[player]+'-'+READS[call],'script':spoken_override,'take':take_number,
                 'mode':DELIVERY[delivery],'actors':{'len':len_voice} if len_voice else {}},)

class Mix:
    CATEGORY=CAT
    RETURN_TYPES=('AUDIO',)
    RETURN_NAMES=('audio',)
    FUNCTION='make'
    DESCRIPTION='Use Audition only first. To keep the exact WAV, change only destination and run again. Reset it before editing.'
    @classmethod
    def INPUT_TYPES(cls):return {'required':{'script':('HITZ_SCRIPT',),'pause_ms':num(215,50,950),
        'cut_head_ms':num(0,0,15000),'cut_tail_ms':num(0,0,15000),'destination':drop(ACTIONS,'audition')}}
    @classmethod
    def IS_CHANGED(cls,**kwargs):
        # Catch changes to local references and the active pack outside ComfyUI.
        # Expensive reads are cached by reference, words and take number in the kit.
        return float('nan')
    def make(self,script,pause_ms,cut_head_ms,cut_tail_ms,destination):
        return (render({'script':script,'gap':pause_ms,'head':cut_head_ms,'tail':cut_tail_ms,'action':ACTIONS[destination]}),)

NODE_CLASS_MAPPINGS={'HitzListenV1':Reference,'HitzActorV1':Profile,'HitzBanterV1':Banter,'HitzRosterV1':Roster,'HitzMixV1':Mix}
NODE_DISPLAY_NAME_MAPPINGS={'HitzListenV1':'Hitz • Original recording','HitzActorV1':'Hitz • Design a voice',
    'HitzBanterV1':'Hitz • Booth dialogue','HitzRosterV1':'Hitz • Player calls','HitzMixV1':'Hitz • Render and trim'}

# Bulk generation intentionally has its own process. The one-take timeout does not apply.
BULK_CASTS={'Both casts':'both','Hitz reference':'hitz','The Penalty Box':'box'}
RANGES={'All names + commentary + preview scenes':'all','All game cues only':'game',
        'Player names only':'names','Commentary + preview scenes':'speech',
        'Sound check (24 per cast)':'check'}
SIZES={'4':'4','8':'8','2':'2','1':'1'}
EXPORT={'Make playback ZIP':'yes','WAVs only':'no'}

class Overnight:
    CATEGORY=CAT
    RETURN_TYPES=('AUDIO',)
    RETURN_NAMES=('listen',)
    OUTPUT_NODE=True
    FUNCTION='record'
    DESCRIPTION='Queue once. The batch keeps approved takes, checkpoints new WAVs and resumes on rerun. Open Overnight_Status.cmd for progress.'
    @classmethod
    def INPUT_TYPES(cls):
        return {'required':{'cast':drop(BULK_CASTS,'both'),'scope':drop(RANGES,'all'),
             'gpu_batch_size':drop(SIZES,'4'),'delivery':drop(DELIVERY,'full'),
             'pause_ms':num(210,50,950),'extra_tries':num(2,0,4),
             'on_finish':drop(EXPORT,'yes'),'keep_windows_awake':('BOOLEAN',{'default':True})}}
    @classmethod
    def IS_CHANGED(cls,**kwargs):return float('nan')
    def record(self,cast,scope,gpu_batch_size,delivery,pause_ms,extra_tries,on_finish,keep_windows_awake):
        cfg={'cast':BULK_CASTS[cast],'scope':RANGES[scope],'bs':int(SIZES[gpu_batch_size]),'mode':DELIVERY[delivery],
             'gap':pause_ms,'retries':extra_tries,'export':EXPORT[on_finish]=='yes','awake':keep_windows_awake}
        return (batch_run(cfg),)

def batch_run(cfg):
    import time
    import uuid
    exe=ROOT/'.venv'/'Scripts'/'python.exe'
    if not exe.is_file():raise RuntimeError('Run Setup_4090.cmd in '+str(ROOT)+' or reconnect to the kit containing .venv.')
    env={k:v for k,v in os.environ.items() if k.upper() not in
         ('PYTHONHOME','PYTHONPATH','VIRTUAL_ENV','PYTHONEXECUTABLE','__PYVENV_LAUNCHER__')}
    env.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',GRADIO_ANALYTICS_ENABLED='False',HF_HUB_DISABLE_TELEMETRY='1')
    folder=ROOT/'Overnight'
    job=folder/'Jobs'/(time.strftime('%Y%m%d-%H%M%S')+'_'+uuid.uuid4().hex[:8])
    job.mkdir(parents=True)
    (job/'request.json').write_text(json.dumps(cfg),encoding='utf8')
    print('[Hitz] Follow progress in',folder/'Status.html',flush=True)
    try:
        from comfy.utils import ProgressBar
        from comfy.model_management import throw_exception_if_processing_interrupted as interrupt
    except ImportError:
        ProgressBar=None
        def interrupt():pass
    bar=ProgressBar(1000) if ProgressBar else None
    last=-1
    with LOCK, (job/'Console.log').open('wb') as log:
        p=subprocess.Popen([str(exe),'-I','-X','utf8','-u',str(HERE/'overnight.py'),str(job)],cwd=ROOT,
          env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,
          creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:
            while p.poll() is None:
                interrupt()
                try:
                    data=json.loads((job/'progress.json').read_bytes())
                    val=data['progress']
                except (OSError,KeyError,ValueError):val=last
                if val!=last:
                    if bar:bar.update_absolute(val)
                    if last<0 or val//25!=last//25:print('[Hitz]',data['phase'],data['done'],'/',data['total'],flush=True)
                    last=val
                time.sleep(.7)
        except BaseException:
            (job/'STOP').touch()
            try:p.wait(timeout=45)
            except subprocess.TimeoutExpired:
                p.terminate()
                try:p.wait(timeout=10)
                except subprocess.TimeoutExpired:p.kill();p.wait()
            raise
    if p.returncode!=0:
        err=job/'error.txt'
        msg=err.read_text('utf8') if err.exists() else 'The voice process exited unexpectedly.'
        raise RuntimeError(msg+' Check '+str(job/'Console.log'))
    if bar:bar.update_absolute(1000)
    print('[Hitz]',(job/'Summary.txt').read_text('utf8'),flush=True)
    return as_audio((job/'Listen.wav').read_bytes())

NODE_CLASS_MAPPINGS['HitzOvernightV2']=Overnight
NODE_DISPLAY_NAME_MAPPINGS['HitzOvernightV2']='Hitz • Overnight recording'
