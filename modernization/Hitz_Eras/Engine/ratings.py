"""Test 06 offline season model. All ratings are custom estimates on the Hitz scale."""
import json
from pathlib import Path
from statistics import mean
from lineup import require

SKATER=(58,64,67,70,73)
GOALIE=(58,64,67,70)
# Stylistic speed floors. These are tuning choices, not measured MPH.
PACE={'Connor McDavid':99,'Nathan MacKinnon':98,'Cale Makar':96,'Quinn Hughes':95,
      'Dylan Larkin':94,'Jack Hughes':95,'Martin Necas':94,'Mathew Barzal':94,
      'Owen Tippett':93,'Adrian Kempe':93,'Macklin Celebrini':94,'Connor Bedard':90}

def grade(v,low=40,high=99):
    return max(low,min(high,round(v)))

def rate(p,i):
    a,b=p['now'],p['prior']
    n=a.get('gp',0)
    m=min(16,b.get('gp',0))
    def mix(key,default,per=True,prior=6):
        def val(row):
            if not row or key not in row:return default
            return row[key]/row['gp'] if per else row[key]
        return (n*val(a)+m*val(b)+prior*default)/(n+m+prior)
    if p['pos']=='G':
        # Separate goalie curve. Regress small samples toward a starter or backup baseline.
        base=.901 if i==18 else .890
        w=min(1,380/max(1,b.get('sa',0)))
        sv=(a.get('sv',0)+w*b.get('sv',0)+240*base)/(a.get('sa',0)+w*b.get('sa',0)+240)
        gaa=(a.get('ga',0)+w*b.get('ga',0)+24)/(a.get('sec',0)/3600+w*b.get('sec',0)/3600+8)
        val=grade(76+360*(sv-.894)+3*(3-gaa)+min(4,n*.16)+(2 if i==18 else 0),59,94)
        return val,[grade(val+d,55,94) for d in (-3,0,2,-1)]
    d=p['pos']=='D'
    unit=([0,0,1,1,2,2][i-12] if 12<=i<=17 else i//3) if i<18 else 4
    role=max(0,3-unit)
    g=mix('g',.06 if d else .07+.068*role)
    a1=mix('a',.13+.06*role if d else .11+.085*role)
    shots=mix('s',1+.35*role)
    toi=mix('toi',60*((15 if d else 10)+2.3*role),False)/60
    usage=toi-(18 if d else 15)
    hits=(a.get('hits',0)+8*(1.25 if d else 1))/(n+8)
    blocks=(a.get('blk',0)+8*(1.25 if d else .55))/(n+8)
    mass=(p['weight'] or 197)-197
    pim=mix('pim',.46)
    pace=max(PACE.get(p['name'],0),grade(67+12*(g+a1)+.86*usage+1.55*shots-.129*mass,48,96))
    passing=grade(53+45*a1+5*g+1.05*usage+3*d)
    contact=grade(41+14*hits+.28*mass+4*d+2*blocks)
    shot=grade(46+51*g+6.5*shots+1.9*a1+.5*usage)
    grit=grade(28+24*pim+6*hits+.15*mass,30,98)
    if d: val=.20*pace+.28*passing+.18*shot+.14*contact+.20*(70+6*blocks+2*usage)
    else: val=.26*pace+.31*passing+.34*shot+.09*contact
    return grade(val+3,49,99),[pace,passing,contact,shot,grit]

def season(rosters):
    db=json.loads(Path(__file__).with_name('season.json').read_bytes())
    require(set(db)==set(rosters),'Wrong season file')
    for club,t in db.items():
        rows=t['players']
        require(len(rows)==23 and t['gp']==t['w']+t['l']+t['ot'],'Invalid team record')
        for i,(p,r) in enumerate(zip(rows,rosters[club])):
            require((p['no'],p['name'],p['pos'])==(int(r['number']),r['first']+' '+r['last'],r['position']),club+' rating mismatch')
            p['ovr'],p['skills']=rate(p,i)
            p['basis']='26–27' if p['now'] else '25–26' if p['prior'] else 'Depth'
        avg=lambda x,y:mean(p['ovr'] for p in rows[x:y])
        t['off']=grade(.60*avg(0,12)+.40*(80+17*(t['gf']/t['gp']-3)))
        t['def']=grade(.60*avg(12,18)+.40*(80+17*(3-t['ga']/t['gp'])))
        t['net']=grade(.75*rows[18]['ovr']+.25*rows[19]['ovr'])
        t['ovr']=grade(.34*t['off']+.28*t['def']+.20*t['net']+.18*(80+44*(t['pts']/(2*t['gp'])-.55)))
    return db

def apply_ratings(players,offsets,ids,team):
    for player_id,p in zip(ids,team['players']):
        fields=GOALIE if p['pos']=='G' else SKATER
        for pos,value in zip(fields,p['skills']):
            players[offsets[player_id]+pos]=value
