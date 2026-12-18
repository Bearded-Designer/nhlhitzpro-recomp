"""Resumable offline recording batches for Hitz Eras. Preview by default."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from engine import BASE, OUT, LocalVoice, VOICES, parse_request,IS_MAC

def tasks(args):
    bank=json.loads((BASE/'Calls.json').read_text(encoding='utf8'))
    voices=bank["voices"].copy()
    for role in voices:
        if getattr(args,role): voices[role]=getattr(args,role)
    styles=args.styles.split(',') if args.styles else []
    if args.player and not re.fullmatch('[A-Z]{3}-[0-9]{2}',args.player):
        raise ValueError('Use the player ID shown in the booth, e.g. EDM-00.')
    if args.scenes and styles: raise ValueError('Styles only apply to players.')
    bad=set(styles)-set(bank['styles'])
    if bad: raise ValueError('Unknown style '+str(sorted(bad)))
    wanted=[]
    for entry in bank['lines']:
        k=entry['id']
        if entry['role'] not in voices:raise ValueError('Missing role')
        if entry.get('style'):
            if args.scenes:continue
            if args.team and k[:3]!=args.team:continue
            if args.player and k[:6]!=args.player:continue
            if styles and entry['style'] not in styles:continue
        elif not args.scenes:continue
        spec={'id':k,'text':entry['context'] if args.context else entry['line'],
              'speaker':voices[entry['role']],'direction':bank['directions'][entry['role']]+' '+entry['note'],
              'slot':args.take}
        wanted.append(parse_request(spec))
    if not wanted:raise ValueError('No matches. Check your team or player ID.')
    return wanted
def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--player',type=str.upper,help='One ID from Player calls, e.g. EDM-00')
    g.add_argument('--team',type=str.upper,help='One three-letter code such as EDM')
    g.add_argument('--scenes',action='store_true')
    g.add_argument('--league',action='store_true',help='All 736 roster slots')
    p.add_argument('--styles',help='Comma-separated name,to,now,by,by2,up,full,normal,goal')
    p.add_argument('--context',action='store_true',help='Generate complete sentences to trim by hand')
    p.add_argument('--take',default='A',choices=['A','B'])
    for role in ('call','pa','color'):p.add_argument('--'+role,choices=VOICES)
    p.add_argument('--run',action='store_true',help='Actually generate. Without this flag only list the plan.')
    p.add_argument('--cpu',action='store_true')
    a=p.parse_args()
    try:queue=tasks(a)
    except ValueError as ex:p.error(str(ex))
    print(len(queue),'lines. First five:')
    for v in queue[:5]:print(' ',v['id'],v['speaker'],v['text'])
    if not a.run:
        print('Planning only. Add --run to generate these lines on this computer.')
        return
    if a.cpu and IS_MAC:p.error('Use MLX on Mac.')
    folder=OUT/'Batch'
    eng=LocalVoice(a.cpu)
    for i,req in enumerate(queue,1):
        mark=hashlib.sha256(json.dumps(req,sort_keys=True).encode()).hexdigest()[:16]
        done=folder/(req['id']+'_'+req['slot']+'_'+mark+'.done')
        if done.exists():
            stem=Path(done.read_text(encoding='utf8')).name
            if (folder/(stem+'.wav')).is_file() and (folder/(stem+'.json')).is_file():
                print(i,'of',len(queue),'already generated',req['id'])
                continue
        print(i,'of',len(queue),req["id"],flush=True)
        _,stem=eng.create(req,folder)
        done.write_text(stem,encoding='utf8')
if __name__=='__main__':main()
