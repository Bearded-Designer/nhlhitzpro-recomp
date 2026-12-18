"""Launch the user's Eras picker. Voice testing uses its own dedicated game folder."""
import os,sys,json,argparse,importlib
from pathlib import Path
from voices import ROOT,PACKS,check,sha,atomic,EVENTS
from game_audio import (BANKS,compile_calls,library_entries,game_bank,digest_prefix,
                        rewrite_suffix,event_header)
TAG='hitz-audio-pilot.txt'
MARK=b'HITZ BOOTH / GENERATED EXHIBITION COPY / v1'
OWN='Hitz Eras - Voice Booth'

def game_class(module,speech,pack):
    class BoothGame(module.Game):
        @property
        def dest(self):return self._voicefolder
        @dest.setter
        def dest(self,original):
            self._voicefolder=original.parent/OWN
        def verify_copy(self):
            # Accept a previous generated tail only in our own tagged folder.
            # The entire original Eras prefix must still hash correctly.
            marker=self.dest/TAG
            check(not module.is_link(self.dest) and marker.is_file() and not module.is_link(marker)
                  and marker.read_bytes()==MARK,'Unrecognized voice test directory. Nothing changed.')
            original={b:self.media[b]['full'] for b in BANKS}
            try:
                for b in BANKS:
                    p=self.dest/'game_files'/'Sound'/(b+'.dat')
                    check(p.is_file() and not module.is_link(p),'Missing or linked test bank.')
                    size=p.stat().st_size
                    orig=self.media[b]['length']
                    check(orig<=size<2**31 and size%2048==0,'Unexpected test bank length.')
                    if size>orig:
                        check(digest_prefix(p,orig)==original[b],'Modified Eras base audio in the test folder.')
                        self.media[b]['full']=digest_prefix(p,size)
                super().verify_copy()
            finally:
                for b in BANKS:self.media[b]['full']=original[b]

        def setup(self,textures=True):
            check(self.voices,'Use the regular Eras launcher for stock audio.')
            if getattr(self,'_booth_ready',False):return
            additions,ev,names=compile_calls(pack,self.media,speech.verify_wav,self.league.headers['BaSpeech'].data)
            existing=self.ready
            super().setup(textures)
            if not existing:atomic(self.dest/TAG,MARK)
            check(self.dest.name==OWN and (self.dest/TAG).read_bytes()==MARK,'Refusing to modify the original game.')
            for b in BANKS:
                p=self.dest/'game_files'/'Sound'/(b+'.dat')
                m=self.media[b]
                if additions[b] or p.stat().st_size!=m['length']:
                    rewrite_suffix(p,m,additions[b])
                m['length']+=len(additions[b])
            for k,v in names.items():self.media[game_bank(k)]['index'][k]=list(v)
            self._voice_events=ev
            self._booth_ready=True
            print('Selected',PACKS[pack],'- working copy:',self.dest,flush=True)

        def apply(self,choices):
            check(getattr(self,'_booth_ready',False),'Finish setup first.')
            result=super().apply(choices)
            if self._voice_events:
                path='Sound/BaSpeech.hdr'
                orig=(self.dest/'game_files'/path).read_bytes()
                changed=event_header(orig,self._voice_events)
                speech.Speech(changed)
                module.replace_set(self.dest/'game_files',{path:changed})
            return result
    return BoothGame

def locate(p):
    saved=ROOT/'eras-path.txt'
    candidates=([p] if p else [])+([Path(saved.read_text('utf8').strip())] if saved.exists() and not p else [])+[ROOT.parent/'Hitz_Eras']
    while True:
        if candidates:path=candidates.pop(0)
        else:
            ans=input('Paste the extracted Hitz_Eras folder containing Eras.cmd, or press Enter to cancel: ').strip().strip('"')
            if not ans:raise SystemExit(0)
            path=Path(ans)
        if path.is_file():path=path.parent
        for folder in (path/'Engine',path/'Hitz_Eras'/'Engine',path):
            if (folder/'play_eras.py').is_file() and (folder/'Content'/'media.json').is_file():
                folder=folder.resolve()
                check(sha((folder/'Content'/'media.json').read_bytes())=='40aebe8fd77e40c91dae9f6e1b8801b5e8095536806c53ea8a4897c38c789e1d','This Eras release uses different speech tables. Choose Test 03 through 06.')
                atomic(saved,str(folder.parent).encode())
                return folder

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--eras',type=Path)
    p.add_argument('--pack',choices=['regular','box','hitz'])
    args,rest=p.parse_known_args()
    if not args.pack:
        print('HITZ ERAS    /    CHOOSE A BROADCAST\n')
        for i,k in enumerate(['box','hitz'],1):print(i,PACKS[k],'-',len(library_entries(k)),'local WAVs')
        print('3 Regular Eras audio and its usual working copy')
        args.pack={'1':'box','2':'hitz','3':'regular'}.get(input('Choice [1]: ').strip() or '1')
        check(args.pack,'Invalid choice.')
    if args.pack!='regular':
        check(bool(library_entries(args.pack)),'Make the pilot for this cast before playing.')
        check('--stock-audio' not in rest,'Stock mode uses the regular launcher.')
    eng=locate(args.eras)
    print('Using Eras engine in',eng)
    sys.path.insert(0,str(eng))
    import play_eras, eras_game, speech
    check(Path(play_eras.__file__).resolve().parent==eng and Path(eras_game.__file__).resolve().parent==eng,'Wrong Eras installation.')
    if args.pack!='regular':
        check(hasattr(speech,'verify_wav') and hasattr(eras_game,'replace_set') and
              hasattr(play_eras,'Game') and hasattr(eras_game.Game,'verify_copy'),'Unknown Eras launcher. Choose Test 03 through 06.')
        play_eras.Game=game_class(eras_game,speech,args.pack)
    sys.argv=[str(eng/'play_eras.py')]+rest
    play_eras.main()
if __name__=='__main__':
    try:main()
    except (ValueError,OSError,RuntimeError) as e:raise SystemExit('Voice test stopped. '+str(e))
