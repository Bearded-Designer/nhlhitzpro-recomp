"""Build a short list of audio cues from the two actually staged teams."""
from speech import Speech, STYLES
from rink import VENUES
from eras import plan
def cue_env(game,choices):
    active=plan(*choices)
    cues={}
    for bank in ('announcer','BaSpeech'):
        directory=game.dest/'game_files'/'Sound'
        groups=Speech((directory/(bank+'.hdr')).read_bytes()).groups
        with (directory/(bank+'.dat')).open('rb') as f:
            for side,key in enumerate(choices[:2]):
                ids=game.league.order[active.index(key)]
                for j,(_,_,table) in enumerate(groups):
                    goal=bank=='announcer'
                    if (goal and j!=5) or (not goal and (j>=len(STYLES) or len(table)<500)):continue
                    for ix in ids:
                        off,n,_=table.get(ix,(0,0,0))
                        if n<128:continue
                        f.seek(off)
                        data=f.read(128)
                        if len(data)<128 or data[:4]!=b'RIFF':continue
                        sig=2166136261
                        for b in data:sig=((sig^b)*16777619)&0xffffffff
                        kind=4+side if goal else (2+side if STYLES[j]=='up' else 1)
                        cues[off,sig]=max(cues.get((off,sig),0),kind)
    result=''.join('%08x%08x%d'%(off,sig,cues[off,sig]) for off,sig in sorted(cues))
    color=VENUES.get(choices[1][2:],{}).get('accent','87cfff')
    return {'NHL_ERAS_CUES':result,'NHL_ERAS_COLOR':color,'NHL_ERAS_FX':game.effects}
