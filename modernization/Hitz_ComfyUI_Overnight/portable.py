"""Create a self-contained playback pack without copying the game, recordings or model files."""
from datetime import datetime
from pathlib import Path
import tempfile,zipfile,os,csv,io,json,struct,sys
BASE=Path(__file__).resolve().parent
if __name__=='__main__':
    sys.path.insert(0,str(BASE))
    settings=BASE/'Comfy'/'linked-kit.json'
    folder=Path(json.loads(settings.read_bytes())['kit']) if settings.exists() else BASE
    if '--start' in sys.argv:
        import subprocess
        exe=folder/'.venv'/'Scripts'/'python.exe'
        if not exe.is_file():raise SystemExit('Run Setup_4090.cmd in '+str(folder))
        raise SystemExit(subprocess.call([str(exe),'-I','-X','utf8','-u',str(BASE/'portable.py')],cwd=folder))

from voices import ROOT,PACKS,EVENTS,PLAYERS,check,sha
from game_audio import library_entries,encode,game_bank
if __name__=='__main__':
    import game_audio
    ROOT=game_audio.ROOT=folder
    print('Reading recorded WAVs from',ROOT)
FILES=('play.py','game_audio.py','Play_With_Voices.cmd')
HOW='''HITZ ERAS   /   PLAYBACK COPY

Extract the whole Hitz_Playback folder. Use Play_With_Voices.cmd with Windows
Python 3.9 or later and your own Eras Test 03 through 06 plus a clean US recomp.
For a fresh Git checkout, run py -3 prepare_audio.py in modernization first.
Choose a cast. If prompted, point to Hitz_Eras and then the clean game folder.
The voice options use a separate Hitz Eras - Voice Booth copy beside that game.
For offline Exhibition only. Use the ordinary Eras option for your usual audio.
The game uses its existing triggers. Other calls retain the normal Eras audio.

All included WAVs are already converted in Cache. Keep both folders together.
If a WAV needs work, change it on the generation PC, export again, and extract
the new folder separately. No neural models, graphics card for generation,
pip dependencies or Internet connection are required here.

Close ComfyUI and the recording tools before launching. No model runs during
the game. The launcher uses the saved WAVs and prepared audio bank entries.
The Eras picker can stay open for matchups. See WAV_Index.csv for the mapping.

Included mapped WAVs
'''
def export(packs=None,progress=None,excluded=None):
    packs = tuple(packs or ('box','hitz'))
    check(any(library_entries(p) for p in packs),'Run Make_Pilot.cmd first or use Studio to save a mapped WAV.')
    path=ROOT/('Hitz_Playback_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f')+'.zip')
    names=[];cache=set();miss=[]
    manifest=dict(packs=PACKS,names=[],events={},audio={})
    csvdata=io.StringIO(newline='')
    rows=csv.writer(csvdata)
    rows.writerow(['Cast','Cue ID','Situation or player','WAV','Duration (s)','Game bank','Status'])
    with tempfile.TemporaryDirectory(dir=ROOT,prefix='.transfer-') as temp:
        out=Path(temp)/path.name
        prefix='Hitz_Playback/'
        with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
            for file in FILES:z.write(BASE/file,prefix+file)
            z.write(BASE/'playback_data.py',prefix+'voices.py')
            for p in packs:
                entries=library_entries(p)
                if entries:print('Preparing',PACKS[p],flush=True)
                for i,(k,src) in enumerate(entries,1):
                    if progress:progress(p,i,len(entries))
                    if excluded and (p,k) in excluded:
                        miss.append(p+'/'+k+'   See Review.csv')
                        rows.writerow([PACKS[p],k,'See Review.csv','','',game_bank(k),'Skipped - recording needs review'])
                        continue
                    if k in EVENTS:title=EVENTS[k]['title']
                    else:
                        slot,read=k.rsplit('-',1)
                        title=' '.join(PLAYERS[slot]['info'][:2])+' / '+read
                    rel='GamePacks/'+p+'/'+k+'.wav'
                    try:
                        data=src.read_bytes()
                        digest=sha(data)
                        encoded=encode(src,k)
                        check(sha(src.read_bytes())==digest,'Changed during export. Close Studio and export again.')
                    except (OSError,ValueError,RuntimeError,EOFError) as exc:
                        miss.append(p+'/'+k+'   '+str(exc));print('Skipped',miss[-1])
                        rows.writerow([PACKS[p],k,title,rel,'',game_bank(k),'Skipped - '+str(exc)])
                        continue
                    z.writestr(prefix+'GamePacks/'+p+'/'+k+'.wav',data)
                    key=prefix+'Cache/adpcm1/'+k+'_'+digest+'.bin'
                    if key not in cache:z.writestr(key,encoded);cache.add(key)
                    names.append(p+'/'+k)
                    manifest['audio'][p+'/'+k]=dict(pcm=digest,encoded=sha(encoded))
                    if k in EVENTS:manifest['events'][k]={t:EVENTS[k][t] for t in ('offset','size','header','seconds')}
                    else:manifest['names'].append(k)
                    rows.writerow([PACKS[p],k,title,rel,round(struct.unpack_from('<I',encoded,48)[0]/22050,3),game_bank(k),'Ready'])
                    if i%25==0:print(i,'of',len(entries),flush=True)
            check(names,'No playable calls. Check the skipped file messages.')
            manifest['names']=sorted(set(manifest['names']))
            z.writestr(prefix+'Playback.json',json.dumps(manifest,indent=2))
            z.writestr(prefix+'WAV_Index.csv',csvdata.getvalue().encode('utf-8-sig'))
            notes=HOW+'\n'.join(names)+'\n'
            if miss:notes+='\nSkipped on export\n'+'\n'.join(miss)+'\n'
            z.writestr(prefix+'PLAYBACK.txt',notes.replace('\n','\r\n').encode())
        with zipfile.ZipFile(out) as z:check(z.testzip() is None,'Could not verify the ZIP.')
        os.replace(out,path)
    print('Saved',len(names),'WAVs. Skipped',len(miss))
    print('Copy this ZIP to the game PC and extract it there:',path)
    return path
if __name__=='__main__':
    try:export()
    except (ValueError,OSError,RuntimeError) as e:raise SystemExit('Export stopped. '+str(e))
