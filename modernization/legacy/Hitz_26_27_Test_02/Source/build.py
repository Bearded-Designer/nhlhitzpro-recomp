"""Build from a local copy of the supported USA files. No supplied recordings in the patch payload."""
from pathlib import Path
import argparse,json,struct,csv
from lineup import ROOT,clubs,patch,slots,digest,require,PAIRS
from speech import Speech,allocate,apply,validate

HASHES={'announcer.dat':'a10c81bd33073a2c19b06268f2ce935c7b7e699a12accb2b64caf6ab4e2eb572',
        'lines.db':'0b5a4c4242ca1ddc548ffd450ab60908b26072fe705ce7fe84f0069e54997dee',
        'players.db':'892630978344759fba0fd5f9ca74e8c8f563ab5781f6c33a67677bd5d3918dfb',
        'teams.db':'5565bb538b22eee52b2ee9dbeb6184a8243d6fdf8d267224be97e39a94693d5d',
        'lineups.db':'2dfd7b91c59dd8aa51548c0b51701d45141ffa47366608ea6f8bdfb6b57eb4ea',
        'rosters.db':'385afe1675074d894e7e9f91b613bcd5890b9109d33a47fee0f446011eefe566',
        'BaSpeech.hdr':'af983e7c3d1ae7e5f046c1e3ef53f8e4d14b7671db8989ae559899506b9dc535',
        'BaSpeech.dat':'e62246a8a84850cc7608835999e2f1244fd4200a7098f8a9d026e509df27311c',
        'announcer.hdr':'1518a5f831207fab9b6027537ecbbf2d1e4be252c4fa9f83e1c1277b00a4210c'}
def output_csv(league,path):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        wr=csv.writer(f)
        wr.writerow(['Team','Club','Slot','Number','First','Last','Position','Shoots or catches','Height','Weight (lb)'])
        for code,players in league.items():
            for i,p in enumerate(players):
                role=('F'+str(1+i//3) if i<12 else 'D'+str(1+(i-12)//2) if i<18
                      else 'Starter' if i==18 else 'Backup' if i==19 else 'Reserve')
                wr.writerow([code,p['club'],role,p['number'],p['first'],p['last'],p['position'],p['hand'],p['height'],p['weight']])
def make(fe,sound,clips,out):
    out.mkdir(exist_ok=True,parents=True)
    league=clubs()
    output_csv(league,out/'Rosters.csv')
    raw,teams,offsets,order=slots(fe)
    expected={}
    for file,h in HASHES.items():
        is_db=file.endswith('.db')
        data=((fe if is_db else sound)/file).read_bytes()
        require(digest(data)==h,'Unexpected original '+file)
        expected[('FE/' if is_db else 'Sound/')+file]=h
    del data
    variants={}
    for pair in PAIRS:
        players,teamdb,assignment=patch(fe,league,pair)
        name='-'.join(pair)
        folder=out/name
        folder.mkdir(exist_ok=True)
        (folder/'players.db').write_bytes(players)
        (folder/'teams.db').write_bytes(teamdb)
        playerkeys={k:f"{p['team']}-{league[p['team']].index(p):02d}" for k,p in assignment.items()}
        types={0:'ANA',1:pair[0],22:pair[1]}
        variants[name]=(folder,playerkeys,types)
        # Whitelist byte changes. Check the untouched league IDs and all 19 dressed slots.
        for pid,o in offsets.items():
            if pid not in assignment:
                require(raw[o:o+140]==players[o:o+140],'Non-NHL player changed')
            else:
                p=assignment[pid]
                require(players[o:o+4]==raw[o:o+4] and players[o+46:o+48]==raw[o+46:o+48] and
                        players[o+55:o+140]==raw[o+55:o+140],'Unexpected field changed')
                require(players[o+4:o+21].split(b'\0')[0].decode('ascii')==p['last'] and
                        players[o+21:o+38].split(b'\0')[0].decode('ascii')==p['first'] and
                        players[o+44]==int(p['number']),'Name/number round trip')
        for ids in order:
            pos=[players[offsets[k]+45] for k in ids]
            require(pos[:12].count(1)+pos[:12].count(2)==12 and pos[12:20]==[3]*6+[0,0],'Dressed position error')
            require(len({players[offsets[k]+44] for k in ids})==23,'Duplicate jersey')
    audio={}
    selected=set(sum(order,[]))
    protected={9999,65535}|selected
    for table in ('rosters','lineups','lines'):
        protected.update(k for k, in struct.iter_unpack('<H',(fe/(table+'.db')).read_bytes()))
    for bank_name in ['BaSpeech','announcer']:
        pa=bank_name=='announcer'
        dat=sound/(bank_name+'.dat')
        original=dat.read_bytes()
        hdr=Speech((sound/(bank_name+'.hdr')).read_bytes())
        unlisted=[]
        if pa:
            # Prefer unassigned slots without a DB row, then higher-numbered IDs.
            unlisted=sorted(hdr.groups[5][2].keys()-protected,key=lambda k:(k in offsets,-k))
            require(len(selected-hdr.groups[5][2].keys())==37,'Unexpected PA mapping')
            require(len(unlisted)>=37,'Insufficient unassigned PA keys')
            unlisted=unlisted[:37]
            print('Reassigned unlisted PA keys',unlisted)
        sparse=out/(bank_name+'.patch')
        addresses=allocate(hdr,selected,clips,sparse,pa)
        changed=apply(bytearray(original),sparse)
        expected['Sound/'+dat.name]=digest(original)
        audio[bank_name]=digest(changed)
        for name,(folder,keys,types) in variants.items():
            data=hdr.render(set(offsets),keys,types,addresses,pa,unlisted)
            total=validate(hdr,Speech(data),original,changed,addresses,keys,types,pa,unlisted)
            print(name,bank_name,total,'updated references verified',flush=True)
            (folder/(bank_name+'.hdr')).write_bytes(data)
        del original,changed
    files={str(p.relative_to(out)).replace(chr(92),'/'):digest(p.read_bytes())
           for p in out.rglob('*') if p.is_file() and p.suffix in ['.db','.hdr','.patch']}
    manifest={'input':expected,'payload':files,'output':audio,'profiles':list(variants)}
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2))
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for arg in ('fe','sound','clips','out'):parser.add_argument(arg,type=Path)
    make(**vars(parser.parse_args()))
