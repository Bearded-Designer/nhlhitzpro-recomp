"""Versioned, portable depth charts. No guest or audio IDs in the save format."""
import json,os,struct,tempfile
from pathlib import Path
from lineup import require,digest
from install import is_link

FORMAT='hitz-eras-lines/1'
DEFAULT_MATCH=['C-ANA','M-ANA','classic']
SLOTS=('1','2','3')
SIX=(0,1,2,12,13,18)
ORDER=list(range(23))
TABLES=('FE/lineups.db','FE/lines.db')
LIMIT=128*1024
MARKER='eras-05-tables.json'

def family(position):
    return position if position in ('G','D') else 'F'

def initial():
    test=ORDER.copy()
    for a,b in [(2,21),(13,22),(18,19)]:
        test[a],test[b]=test[b],test[a]
    return {'format':FORMAT,'match':DEFAULT_MATCH.copy(),
            'teams':{'M-ANA':dict(active='0',slots={'1':dict(name='Bench test',order=test)})}}

def validate(book,league):
    require(type(book) is dict and set(book)=={'format','match','teams'} and book['format']==FORMAT,
            'Choose a Test 05 lineup export.')
    match=book['match']
    clubs={t['id']:t for t in league.teams_list}
    require(type(match) is list and len(match)==3 and all(isinstance(x,str) for x in match)
            and match[0] in clubs and match[1] in clubs and match[0]!=match[1]
            and match[2] in ('modern','classic'),'Invalid saved matchup.')
    require(type(book['teams']) is dict and set(book['teams'])<=clubs.keys(),'Unknown team in lineup file.')
    for key,item in book['teams'].items():
        require(type(item) is dict and set(item)=={'active','slots'} and type(item['slots']) is dict
                and set(item['slots'])<=set(SLOTS) and isinstance(item['active'],str)
                and (item['active']=='0' or item['active'] in item['slots']),'Choose an existing lineup for '+key+'.')
        people=clubs[key]['people']
        roles=[family(r[3]) for r in people]
        for slot,row in item['slots'].items():
            require(type(row) is dict and set(row)=={'name','order'},'Invalid lineup for '+key+'.')
            name=row['name']
            require(type(name) is str and name==name.strip() and 0<len(name)<=30 and name.isprintable()
                    and all(ord(c)<=65535 for c in name),'Use a plain name up to 30 characters.')
            seq=row['order']
            require(type(seq) is list and len(seq)==23 and all(type(i) is int for i in seq) and sorted(seq)==ORDER,
                    'Every lineup needs all 23 players exactly once.')
            require(all(roles[i]==roles[j] for i,j in enumerate(seq)),
                    'Swap forwards with forwards, defense with defense, and goalies with goalies.')
    return book

def atomic(path,data):
    require(not path.is_symlink() and (not path.exists() or (path.is_file() and not is_link(path))),
            'Unexpected file link or directory at '+str(path))
    with tempfile.TemporaryDirectory(dir=path.parent,prefix='.eras-') as tmp:
        f=Path(tmp)/'new.json'
        f.write_bytes(data)
        require(f.read_bytes()==data,'Failed to stage '+path.name)
        os.replace(f,path)

def encode(book):
    return (json.dumps(book,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode('utf-8')

class LineBook:
    def __init__(self,league,path):
        self.path=path
        self.league=league
        self.book,self.revision=self.read()

    def read(self):
        if self.path is None or not self.path.exists():
            return validate(initial(),self.league),'new'
        require(self.path.is_file() and not is_link(self.path) and self.path.stat().st_size<=LIMIT,
                'Unexpected lineup file. Move it aside before reopening.')
        raw=self.path.read_bytes()
        return validate(json.loads(raw.decode('utf-8-sig')),self.league),digest(raw)

    def check(self,revision):
        require(revision==self.revision==self.read()[1],'Lineups changed in another window. Reload this picker.')

    def save(self,book,revision):
        self.check(revision)
        data=encode(validate(book,self.league))
        require(len(data)<=LIMIT,'Lineup data is too large.')
        require(self.path is not None,'Read-only lineup file.')
        if self.revision!='new':
            atomic(self.path.with_name('Hitz_Lineups.previous.json'),encode(self.book))
        atomic(self.path,data)
        self.book=json.loads(data)
        self.revision=digest(data)
        return self.revision

def selected(book,key):
    entry=book['teams'].get(key)
    if entry and entry['active']!='0':
        return entry['slots'][entry['active']]
    return None

def build_lines(league,originals,active,choices,book):
    """Resolve the host slot after both clubs have been selected. Change IDs only in the two lineup tables."""
    validate(book,league)
    lines,starters=(bytearray(originals[f]) for f in TABLES)
    require(len(lines)==61*38 and len(starters)==53*12,'Unsupported starting line tables.')
    for key in choices[:2]:
        saved=selected(book,key)
        if not saved:continue
        i=active.index(key)
        ids=[league.order[i][j] for j in saved['order']]
        require(len(set(ids))==23 and i<30,'Unexpected player IDs.')
        struct.pack_into('<19H',lines,i*38,*ids[:19])
        struct.pack_into('<6H',starters,i*12,*(ids[j] for j in SIX))
    return dict(zip(TABLES,(bytes(lines),bytes(starters))))

class LineGuard:
    """Record authorized table changes and detect outside edits even after an interrupted session."""
    def __init__(self,root,dest):
        self.stock={f:(root/f).read_bytes() for f in TABLES}
        self.dest=dest/'game_files'
        self.marker=dest/'data'/MARKER

    def inspect(self):
        allowed={f:[] for f in TABLES}
        if self.marker.exists():
            require(self.marker.is_file() and not is_link(self.marker) and self.marker.stat().st_size<4096,
                    'Unexpected recovery record.')
            m=json.loads(self.marker.read_bytes())
            require(type(m) is dict and m.get('kind')==FORMAT and type(m.get('allowed')) is dict
                    and set(m['allowed'])==set(TABLES) and all(type(v) is list for v in m['allowed'].values()),
                    'Invalid lineup recovery record.')
            allowed=m['allowed']
        result={}
        for f in TABLES:
            path=self.dest/f
            require(path.is_file() and not is_link(path) and path.stat().st_size==len(self.stock[f]),
                    'Unexpected lineup file '+f)
            raw=path.read_bytes()
            require(raw==self.stock[f] or digest(raw) in allowed[f],
                    'External changes detected in the Eras copy of '+f+'. Preserve those edits before launching.')
            result[f]=raw
        return result

    def prepare(self,tables):
        old=self.inspect()
        if old==tables:return {}
        allowed={f:[digest(old[f]),digest(tables[f])] for f in TABLES}
        atomic(self.marker,encode(dict(kind=FORMAT,allowed=allowed)))
        return {f:tables[f] for f in TABLES if old[f]!=tables[f]}

    def clear_if_stock(self):
        if self.marker.exists() and self.inspect()==self.stock:
            self.marker.unlink()

    def restore(self,replace):
        if not self.marker.exists():return
        changed=self.prepare(self.stock)
        if changed:replace(self.dest,changed)
        self.clear_if_stock()
