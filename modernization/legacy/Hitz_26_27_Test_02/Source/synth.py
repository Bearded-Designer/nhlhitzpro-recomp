"""Offline authoring only. Python 3.12, NumPy, SciPy and Flite. The Windows player needs none of these."""
import ctypes as ct, numpy as np
class Wave(ct.Structure):
 _fields_=[('type',ct.c_char_p),('sr',ct.c_int),('ns',ct.c_int),('nc',ct.c_int),('s',ct.POINTER(ct.c_short))]
fl=ct.CDLL("libflite.so.1",mode=ct.RTLD_GLOBAL)
fl.flite_init()
fl.flite_text_to_wave.restype=ct.POINTER(Wave)
fl.flite_text_to_wave.argtypes=[ct.c_char_p,ct.c_void_p]
fl.delete_wave.argtypes=[ct.POINTER(Wave)]
def init(voice):
 lib=ct.CDLL("libflite_cmu_us_"+voice+".so.1")
 v=getattr(lib,'register_cmu_us_'+voice)
 v.restype=ct.c_void_p
 return v(None)
def synth(text,v):
 w=fl.flite_text_to_wave(text.encode(),v)
 a=w.contents
 n=a.ns
 if a.sr!=16000:print('sr',a.sr)
 b=ct.string_at(a.s,2*a.ns)
 fl.delete_wave(w)
 return np.frombuffer(b,dtype='<i2')

import audioop, struct, re
from pathlib import Path
from functools import lru_cache

# Common corrections for the local English voice. These are editable approximations.
WORDS={
 'McDavid':'McDavid','MacKinnon':'Mack Kinnon','Draisaitl':'Drysightle','Nugent-Hopkins':'New gent Hopkins',
 'Ovechkin':'Ovechkin','Kucherov':'Koo chair off','Vasilevskiy':'Vass ill eff ski','Pastrnak':'Pahster knock',
 'Zibanejad':'Zee ban eh jad','Rantanen':'Ran tah nen','Kaprizov':'Kah pree zoff','Kopitar':'Koh pee tar',
 'Makar':'Muh car','Cale':'Kale','Tkachuk':'Kuh chuck','Stutzle':'Shtoot sluh','Stamkos':'Stam koss',
 'Hellebuyck':'Hell uh buck','Beniers':'Beneers','Carlsson':'Carl son','LaCombe':'Lah comb',
 'Eichel':'Eye kull','Marner':'Mahr ner','Dostal':'Doh stall','Konecny':'Kuh neck nee',
 'Bedard':'Buh dard','Caufield':'Caw field','Scheifele':'Shy flee','Bouchard':'Boo shard',
 'Shesterkin':'Shes ter kin','Gauthier':'Go tee ay','Sennecke':'Sen eh kah','Zucker':'Zoo ker',
 'Hischier':'Hee sheer','Josi':'Yo see','Nylander':'Nee land er','Barkov':'Bar koff','Celebrini':'Sell uh bree nee',
 'Macklin':'Mack linn','Reinhart':'Rine heart','Zacha':'Zah kuh','Svechnikov':'Svetch nee koff',
 'Aho':'Ah hoe','Kakko':'Kah ko','Rielly':'Riley','Zegras':'Zee grass','Hertl':'Hurtle',
 'Tavares':'Tah var ez','Rasmussen':'Rass mus sen','Panarin':'Pah nar in','Marchand':'Mar shand',
 'Kreider':'Cry der','Pettersson':'Pet er son','Suzuki':'Soo zoo kee','Guentzel':'Gent zull',
 'Keller':'Keller','Oettinger':'Ott in jer','Roope':'Roo pay','Hintz':'Hints','Dahlin':'Dah leen',
 'Doughty':'Dow tee','Heiskanen':'Hay skuh nen','Swayman':'Sway man','Sergachev':'Sir gah chev',
 'Bratt':'Brat','Necas':'Nay chass','Slafkovsky':'Slaf kof ski','Kane':'Kain','McAvoy':'Mack uh voy',
 'Auston':'Austin','Sidney':'Sid nee','Elias':'Eh lee as','Andrei':'Ahn dray','Mikko':'Mee ko',
 'JJ':'Jay Jay','J.T.':'Jay Tee','J.J.':'Jay Jay','A.J.':'Ay Jay','T.J.':'Tee Jay','J.-G.':'Jay Gee',
 'Tage':'Tayj','Kirill':'Kih reel','Jarvis':'Jar viss','Dubois':'Doo bwah','Malkin':'Mall kin',
 'Letang':'Luh tang','Ekblad':'Eck blad','Gudas':'Goo dass','Rasmus':'Rass mus','Boeser':'Bess er',
 'Oilers':'Oil ers','Kraken':'Kracken','Winnipeg':'Win uh peg','Vegas':'Vay gus','Ducks':'Ducks',
 'Silovs':'Shee loffs','Lafreniere':'Lah fren yair','Kopta':'Kopp tah','Daccord':'Dah core',
 'Podkolzin':'Pud coal zin','Duchene':'Doo shane','Foegele':'Foe gull','Gourde':'Gord',
 'Hyman':'High man','Kuzmenko':'Kooz men ko','Schmaltz':'Shmaltz',
 'Dobes':'Doe besh','Knies':'Nies','Rakell':'Rah kell','Hughes':'Hews','Reaves':'Reeves',
 'Zellweger':'Zell way ger','Guhle':'Gool ee','Lindholm':'Lind holm','Fiala':'Fee ah lah',
 'Mintyukov':'Min tyoo koff','Mrazek':'Mrah zek','Vilardi':'Vih lar dee','St.':'Saint',
 'McQueen':'Mack Queen','Moser':'Mo zer','Ostlund':'Ost lund','Grubauer':'Groo bow er'
}
def pronounce(word):
    if word in WORDS: return WORDS[word]
    return re.sub('^Mc(?=[A-Z])','Mack ',word).replace('-',' ')

@lru_cache(maxsize=2)
def engine(voice):
    return init(voice)

@lru_cache(maxsize=10)
def samples(text,voice):
    from scipy.signal import resample_poly, butter, sosfilt
    s=synth(text,engine(voice)).astype(float)
    nz=np.flatnonzero(abs(s)>max(50,np.max(abs(s))*0.012))
    if not nz.size: raise ValueError('Silent: '+text)
    s=s[max(0,nz[0]-300):nz[-1]+800]
    # A little presence, compression, short edge ramps and headroom.
    s=sosfilt(butter(2,105,fs=16000,btype='highpass',output='sos'),s)
    s=s+0.52*np.diff(s,prepend=0)
    s=np.tanh(s/(np.sqrt(np.mean(s*s))*3.05))*27800
    s[:64]*=np.linspace(0,1,64);s[-112:]*=np.linspace(1,0,112)
    return resample_poly(s,441,320)

NIBBLES=bytes((i>>4)|((i&15)<<4) for i in range(256))
def encode(data):
    # Xbox IMA: each 36-byte block begins with a predictor and step index.
    # The game plays 64 frames and discards the decoder's extra sample.
    size=len(data)
    signal=np.pad(np.clip(np.rint(data),-32767,32767).astype('<i2'),(0,(-size)%2048))
    raw=signal.tobytes(); packed=bytearray(); index=0
    for i in range(0,len(raw),128):
        start=struct.unpack_from('<h',raw,i)[0]
        packed.extend(struct.pack('<hBB',start,index,0))
        stream,(_,index)=audioop.lin2adpcm(raw[i+2:i+128]+raw[i+126:i+128],2,(start,index))
        packed.extend(stream.translate(NIBBLES))
    n=len(packed)
    return struct.pack('<4sI8sIHHIIHHHH4sII4sI',b'RIFF',52+n,b'WAVEfmt ',20,105,1,
                       22050,12403,36,4,2,64,b'fact',4,size,b'data',n)+packed

RATE=22050

def deliver(a,speed,shape=0):
    # A small pitch lift on the stressed part of a call, easing back at the end.
    if not shape:
        return np.interp(np.arange(0,len(a),speed),np.arange(len(a)),a)
    x=np.linspace(0,1,len(a))
    contour=shape*np.interp(x,[0,.2,.45,.73,1],[0,0.28,1,0.15,-.65])
    ticks=np.cumsum(1/(speed*(1+contour)))
    return np.interp(np.arange(1,ticks[-1]+1),ticks,a)

def sound(text,speed=1.04,excited=False):
    a=deliver(samples(text,'slt'),speed,0.084 if excited else 0.025)
    return encode(a*.94)

@lru_cache(maxsize=2)
def hall(goal):
    # Deterministic simulated room. Both early reflections and diffuse decay are baked in.
    sec=.33 if goal else .225
    t=np.arange(round(sec*RATE))/RATE
    ir=np.random.default_rng(26).standard_normal(len(t))*np.exp(-5*t/sec)
    ir[:530]=0
    ir*=.21/np.linalg.norm(ir)
    ir[0]=1.
    for ms,gain in [(28,.15),(48,-.12),(73,.14),(101,.09),(152,-.065),(185,.04)]:
        ir[round(ms*.001*RATE)]+=gain
    return ir

def pa_call(text,goal=False,first=None):
    from scipy.signal import butter,sosfilt,oaconvolve
    if first and goal:
        # Leave a short beat before an emphatic surname.
        intro=deliver(samples(first+'!','rms'),1.075,.09)
        last=deliver(samples(text+'!','rms'),1.01,.125)
        a=np.r_[.85*intro,np.zeros(950),last]
    else:
        a=deliver(samples(((first+' ') if first else '')+text+('!' if goal else '.'),'rms'),
                  1.06 if goal else 1.075,.1 if goal else .025)
    a=sosfilt(butter(2,[155,5150],btype='bandpass',fs=RATE,output='sos'),a)
    a=oaconvolve(a,hall(goal))
    a=np.tanh(a/(22000 if goal else 25200))*28600
    a[-350:]*=np.linspace(1,0,350)
    return encode(a)

def phrases(name,first):
    return {'by':('By '+name+'.',1.025),'by2':('By '+name+'!',1.062,True),
            'name':(name+'.',1.01),'up':(name+'!',1.068,True),'to':('To '+name+'.',1.042),
            'now':('Now '+name+'.',1.042),'full':(first+' '+name+'!',1.01,True)}
def job(job):
    code,i,p,folder=job
    name=' '.join(pronounce(w) for w in p['last'].split())
    first=pronounce(p['first'])
    for style,params in phrases(name,first).items():
        target=folder/f'{code}-{i:02d}-{style}.wav'
        if not target.exists():
            target.write_bytes(sound(*params))
    for style in ['goal','normal']:
        target=folder/'pa'/f'{code}-{i:02d}-{style}.wav'
        if not target.exists():
            target.write_bytes(pa_call(name,style=='goal',first))

def render(folder):
    from lineup import clubs,EXTRAS
    import multiprocessing as mp
    (folder/'pa').mkdir(parents=True,exist_ok=True)
    jobs=[(code,i,p,folder) for code,players in clubs().items() for i,p in enumerate(players)]
    with mp.Pool(5) as pool:
        for i,x in enumerate(pool.imap_unordered(job,jobs)):
            if i%100==0: print('Players',i,flush=True)
    for code,(city,nick,arena,location) in EXTRAS.items():
        nick=pronounce(nick)
        city=pronounce(city)
        for i,(phrase,speed) in enumerate([('The '+city+' '+nick,1.015),('The '+city+' '+nick,1.068),
                                    ('The '+nick,1.01),('The '+nick,1.07),('The '+nick,1.025),
                                    ('Today we are in '+location+' for this match up',1.055),('The '+nick,1.05)]):
            (folder/f'{code}-team-{i}.wav').write_bytes(sound(phrase+'.',speed,i in (1,3,6)))
        for i,text in enumerate([city+' goal',city+' goal',city+' penalty',
                                 'Now in net for '+city,'Time out called by '+city]):
            (folder/'pa'/f'{code}-team-{i}.wav').write_bytes(pa_call(text,i==0))
if __name__=='__main__':
    import sys
    render(Path(sys.argv[1]))
