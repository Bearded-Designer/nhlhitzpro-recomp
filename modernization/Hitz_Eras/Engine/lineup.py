"""Build the 23-player line lists and patch only identified fields in the USA database."""
from pathlib import Path
import csv,struct,hashlib,unicodedata
from collections import Counter
ROOT=Path(__file__).resolve().parent
CODES='ANA ATL BOS BUF CGY CAR CHI COL CBJ DAL DET EDM FLA LAK MIN MTL NSH NJD NYI NYR OTT PHI PHX PIT SJS STL TBL TOR VAN WSH'.split()
EXTRAS={'WPG':('Winnipeg','Jets','Canada Life Centre','Winnipeg, Manitoba'),
        'SEA':('Seattle','Kraken','Climate Pledge Arena','Seattle, Washington'),
        'UTA':('Utah','Mammoth','Delta Center','Salt Lake City, Utah'),
        'VGK':('Vegas','Golden Knights','T-Mobile Arena','Las Vegas, Nevada'),
        'ANA':('Anaheim','Ducks','Honda Center','Anaheim, California')}
# Atlanta and Phoenix are the two rotating team slots. Keep the natural successor if present.
PAIRS=[('WPG','UTA'),('SEA','VGK'),('WPG','SEA'),('WPG','VGK'),('SEA','UTA'),('VGK','UTA')]
POS={'G':0,'C':1,'LW':2,'RW':2,'D':3}
def require(cond,msg):
    if not cond: raise ValueError(msg)
def readcsv(file):
    with (ROOT/file).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))
def rank(players,names):
    rest=list(players);order=[]
    for word in names.split():
        match=next((p for p in rest if p['last']==word.replace('_',' ')),None)
        require(match is not None, f"Depth chart mismatch: {word}")
        order.append(match);rest.remove(match)
    return order+rest
def clubs():
    result={}
    for p in readcsv('league.csv'):
        if p['team']=='DET' and p['last']=='Bryson': p['number']='78'
        if p['team']=='WSH' and p['last']=='St. Ivany': p['number']='29'
        result.setdefault(p['team'],[]).append(p)
    for p in readcsv('changes.csv'):
        club=result[p['team']]
        if p['replace']:
            matches=[q for q in club if q['last']==p['replace']]
            require(len(matches)==1,str(p));club.remove(matches[0])
        if p['first']:
            club.append({**p,'club':club[0]['club'],'height':'','weight':''})
    for line in (ROOT/'depth.txt').read_text().splitlines():
        code=line[:3]; f,d,g=line[4:].split('|')
        team=result[code]
        require(len(team)==23 and len({p['number'] for p in team})==23,code+' must have 23 unique numbers')
        for p in team:
            require(1<=int(p['number'])<=99 and p['position'] in POS and p['hand'] in ('','L','R'),str(p))
        forwards=rank([p for p in team if p['position'] in ('C','LW','RW')],f)
        defense=rank([p for p in team if p['position']=='D'],d)
        goalies=rank([p for p in team if p['position']=='G'],g)
        require(len(forwards)>=12 and len(defense)>=6 and len(goalies)==2,code)
        # The original 19 dressed slots are 12 forwards, 6 defense and the starter.
        result[code]=forwards[:12]+defense[:6]+goalies+forwards[12:]+defense[6:]
    require(set(result)==(set(CODES)-{'ATL','PHX'})|set(EXTRAS), 'Check team list')
    return result
def clean(value):
    return unicodedata.normalize('NFKD',value).encode('ascii','ignore')
def field(value,n):
    v=clean(value)
    require(len(v)<n and b'\0' not in v, f"Name too long: {value}")
    return v.ljust(n,b'\0')
def digest(data):
    return hashlib.sha256(data).hexdigest()
def chunks(data,n):
    require(len(data)%n==0,'Unexpected database size')
    return [data[i:i+n] for i in range(0,len(data),n)]
def slots(folder):
    read=lambda file: (folder/(file+'.db')).read_bytes()
    players=bytearray(read('players'));teams=bytearray(read('teams'))
    offsets={struct.unpack_from('<I',p)[0]:140*i for i,p in enumerate(chunks(players,140))}
    require(len(offsets)==1582 and len(teams)==216*61,'Wrong data edition')
    roster=list(struct.iter_unpack('<40H',read('rosters')))
    lines=list(struct.iter_unpack('<19H',read('lineups')))
    mapping=[]
    for i in range(30):
        ids=set(roster[i])-{65535}
        active=list(lines[i])
        require(len(ids)==23 and len(set(active))==19 and set(active)<=ids and ids<=offsets.keys(),'Invalid roster')
        reserves=sorted(ids-set(active),key=lambda k:(players[offsets[k]+45],k))
        require(players[offsets[reserves[0]]+45]==0,'Missing backup goalie')
        mapping.append(active+reserves)
    require(len(set(sum(mapping,[])))==690,'Duplicate NHL IDs')
    return players,teams,offsets,mapping
def patch(folder,league,pair):
    players,teams,offsets,mapping=slots(folder)
    assignment={};codes=CODES.copy();codes[1],codes[22]=pair
    for i,team in enumerate(codes):
        set_club(players,teams,offsets,mapping,i,team,league[team],assignment)
    require(len(players)==221480 and len(teams)==13176,'Output length mismatch')
    return players,teams,assignment

def set_club(players,teams,offsets,mapping,i,team,rows,assignment):
    """Map 23 players onto existing IDs. Both profile and cross-era builds use this layout."""
    require(len(mapping[i])==len(rows)==23, 'Each NHL slot needs 23 players')
    if team in EXTRAS:
        city,nick,arena,where=EXTRAS[team]
        for x,n,v in [(4,32,city),(36,32,nick),(68,40,city+' '+nick),(108,4,team),
                      (112,40,arena),(152,32,where)]:
            start=216*i+x
            teams[start:start+n]=field(v,n)
    for player_id,p in zip(mapping[i],rows):
        o=offsets[player_id]
        initial=p['first'][0]+'.'
        players[o+4:o+44]=field(p['last'],17)+field(p['first'],17)+field(initial,6)
        players[o+44:o+46]=bytes((int(p['number']),POS[p['position']]))
        if p['height'] and p['weight']:
            feet,inches=map(int,p['height'].split('-'))
            h=feet*12+inches; w=int(p['weight'])
            require(55<h<90 and 100<w<350, p['last'])
            struct.pack_into('<BBHH',players,o+48,round(h*2.54),h,round(w*0.45359237),w)
        if p['hand']:
            players[o+54]=int(p['hand']=='R')
        assignment[player_id]=p
