"""Local pilot builder and resumable line renderer."""
import argparse,os
import numpy as np
from voices import (Renderer, ROOT, OPENING, ALL_NAMES, PACKS, EVENTS, PLAYERS, GAME, address,
                    raw_audio, spec, approve, check, atomic, join, wav)

def queue(scope,player=None,team=None):
    if scope=='opening':return OPENING
    if scope=='pilot':
        # Four players on three teams, four styles apiece.
        return list(dict.fromkeys(OPENING+list(EVENTS)+[p+'-'+style for p in ('EDM-00','EDM-03','PIT-00','ANA-00') for style in ('name','up','to','goal')]))
    if scope=='events':return list(EVENTS)
    names=sorted(ALL_NAMES)
    if player:names=[k for k in names if k.startswith(player.upper()+'-')]
    if team:names=[k for k in names if k.startswith(team.upper()+'-')]
    check(bool(names),'No matching player. Use e.g. EDM-00 or ANA.')
    return names

def pilot(engine,pack,ids,mode='full'):
    saved=ROOT/'GamePacks'/pack;made=0
    for j,k in enumerate(ids):
        p=saved/(k+'.wav')
        if p.exists():
            print('Keep',k,flush=True);continue
        print(f'{PACKS[pack]}   {j+1}/{len(ids)}   {k}',flush=True)
        key,data,meta=engine.render(spec(pack,k,mode=mode))
        approve(pack,k,key);made+=1
        if k in EVENTS and meta['seconds']>EVENTS[k]['seconds']+.5:
            print('Listen for timing on',k,'in Studio.',flush=True)
        if k==OPENING[-1]:reel(pack)
    reel(pack)
    print('Generated',made,'new WAVs. Kept',len(ids)-made,'previous WAVs.')
def preview_audio(f):
    import math
    from game_audio import read_pcm
    from scipy.signal import resample_poly
    x,rate=read_pcm(f)
    div=math.gcd(rate,24000)
    return x if rate==24000 else resample_poly(x,24000//div,rate//div)
def reel(pack):
    paths=[ROOT/'GamePacks'/pack/(k+'.wav') for k in OPENING]
    if all(f.exists() for f in paths):
        target=ROOT/('Listen_'+pack+'.wav')
        try:atomic(target,wav(join([preview_audio(f) for f in paths],650)))
        except (OSError,EOFError,ValueError,RuntimeError) as err:
            print('Could not assemble preview. Check the five audition WAVs.',err);return
        return target
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pack',choices=['box','hitz','both'])
    p.add_argument('--scope',choices=['opening','pilot','events','roster'])
    p.add_argument('--player');p.add_argument('--team')
    p.add_argument('--mode',choices=['full','tone'],default='full')
    p.add_argument('--plan',action='store_true')
    a=p.parse_args()
    if a.player or a.team:
        if a.scope and a.scope!='roster':p.error('A team or player needs roster scope.')
        a.scope='roster'
    if not a.pack:
        print('1   The Penalty Box  |  Len and Gus\n2   Hitz reference    |  from your recordings\n3   Both casts')
        a.pack={'1':'box','2':'hitz','3':'both'}.get(input('Cast [1]: ').strip() or '1')
        check(a.pack,'Invalid choice.')
    if not a.scope:
        print('1   Five cues per cast (quick audition)\n2   33 situations + 16 name reads per cast (Exhibition pilot)')
        a.scope={'1':'opening','2':'pilot'}.get(input('Set [1]: ').strip() or '1')
        check(a.scope,'Invalid choice.')
    ids=queue(a.scope,a.player,a.team)
    engine=Renderer()
    for pack in (('box','hitz') if a.pack=='both' else (a.pack,)):
        print(PACKS[pack],len(ids),'WAVs.',flush=True)
        if a.plan:print('First five:',ids[:5]);continue
        pilot(engine,pack,ids,a.mode)
        target=reel(pack)
        if target:print('Listen to',target)
    if not a.plan:print('Done. Use Studio.cmd to compare or edit, Play_With_Voices.cmd to test.')
if __name__=='__main__':main()
