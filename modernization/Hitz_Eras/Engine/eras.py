"""Roster selection and the fixed-record adapter for NHL Hitz Pro USA."""
import struct
from ratings import season,apply_ratings
from functools import lru_cache
from lineup import CODES, EXTRAS, clubs, field, require, set_club, slots
from speech import Speech, STYLES
from rink import VENUES,place

BANKS = ('BaSpeech', 'announcer')
ROTATING = (CODES.index('ATL'), CODES.index('PHX'))
EXPANSION = ('WPG', 'UTA', 'SEA', 'VGK')
MODERN = sorted((set(CODES) - {'ATL', 'PHX'}) | set(EXTRAS))
CLASSIC_KEYS = tuple('C-' + c for c in CODES)
MODERN_KEYS = tuple('M-' + c for c in MODERN)
KEYS = CLASSIC_KEYS + MODERN_KEYS
DEFAULT = ('C-ANA', 'M-ANA', 'classic')
# A native F1 menu and the standalone picker use the same 0..61 indices.
EXIT_TAG = 0x45520000

def env_value(away, home, base):
    return 'v1,%d,%d,%d' % (KEYS.index(away), KEYS.index(home), int(base == 'modern'))

def decode_exit(result):
    if result & 0xFFFFE000 != EXIT_TAG:
        return None
    a,b = (result >> 6) & 63, result & 63
    if max(a,b) >= len(KEYS) or a == b:
        return None
    return KEYS[a], KEYS[b], ('modern' if result & 4096 else 'classic')

def plan(away, home, base):
    """Reserve classics first so both vintages of one franchise can face each other."""
    require(away in KEYS and home in KEYS and away != home, 'Select two different club and season combinations.')
    require(base in ('classic','modern'), 'Unknown league setting.')
    active = [None]*30
    choices = (away, home)
    for key in choices:
        if key.startswith('C-'):
            active[CODES.index(key[2:])] = key
    for key in choices:
        if not key.startswith('M-'):
            continue
        code = key[2:]
        host = (CODES.index(code) if code in CODES else
                ROTATING[0] if code in ('WPG','SEA') else ROTATING[1])
        if active[host]:
            host = next(i for i in ROTATING if not active[i])
        active[host] = key
    for i in range(30):
        if active[i]:
            continue
        if base == 'classic':
            active[i] = CLASSIC_KEYS[i]
        elif i not in ROTATING:
            active[i] = 'M-' + CODES[i]
        else:
            priority = EXPANSION if i == ROTATING[0] else ('UTA','WPG','VGK','SEA')
            active[i] = next('M-'+code for code in priority if 'M-'+code not in active)
    require(len(set(active)) == 30 and all(k in active for k in choices), 'Invalid club assignment')
    return tuple(active)

def word(data, at, width):
    return data[at:at+width].split(b'\0',1)[0].decode('cp1252').strip()

class League:
    def __init__(self, fe, sound, media=None):
        self.players, self.teams, self.offsets, self.order = slots(fe)
        self.modern = clubs()
        self.season = season(self.modern)
        self.rated = True
        self.headers = {b: Speech((sound/(b+'.hdr')).read_bytes()) for b in BANKS}
        used = {9999,65535}
        for table in ('rosters','lineups','lines'):
            used.update(k for k, in struct.iter_unpack('<H',(fe/(table+'.db')).read_bytes()))
        self.spare = sorted(self.headers['announcer'].groups[5][2].keys()-used,
                            key=lambda k:(k in self.offsets, -k))
        self.media = media
        self.teams_list = [self.describe(k) for k in KEYS]

    def describe(self,key):
        code = key[2:]
        modern = key.startswith('M-')
        if modern:
            rows = self.modern[code]
            name = rows[0]['club']
            people = [[int(r['number']), r['first'], r['last'], r['position']] for r in rows]
        else:
            i = CODES.index(code)
            name = word(self.teams,216*i+68,40)
            people = []
            for player in self.order[i]:
                off = self.offsets[player]
                p = self.players
                people.append([p[off+44],word(p,off+21,17),word(p,off+4,17),
                               ('G','C','W','D')[p[off+45]]])
        venue = VENUES[code]['venue'] if modern else word(self.teams,216*i+112,40)
        return dict(id=key,code=code,modern=modern,name=name,people=people,venue=venue)

    def tables(self, active):
        require(len(active)==30 and len(set(active))==30, 'Invalid roster count')
        players,teams = self.players.copy(),self.teams.copy()
        calls, specials, aliases, assigned = {}, {}, {}, {}
        for i,key in enumerate(active):
            if key == CLASSIC_KEYS[i]:
                continue
            require(key in MODERN_KEYS and (i in ROTATING or key[2:]==CODES[i]),'Invalid team slot')
            code = key[2:]
            start = 216*i
            if code in EXTRAS:
                specials[i] = code
            elif code != CODES[i]:
                origin = CODES.index(code)
                aliases[i] = origin
                teams[start+4:start+184] = self.teams[216*origin+4:216*origin+184]
            set_club(players,teams,self.offsets,self.order,i,code,self.modern[code],assigned)
            if self.rated: apply_ratings(players,self.offsets,self.order[i],self.season[code])
            venue = VENUES[code]
            teams[start+112:start+152] = field(venue['venue'],40)
            teams[start+152:start+184] = field(place(venue),32)
            # Mark both name fields so that a same-franchise game has two distinct labels.
            # The suffix only affects these two display fields.
            for pos,length in ((36,32),(68,40)):
                label = word(teams,start+pos,length) + " '27"
                teams[start+pos:start+pos+length] = field(label,length)
            for j,k in enumerate(self.order[i]):
                calls[k] = f'{code}-{j:02d}'
        require(len(players)==len(self.players) and len(teams)==len(self.teams),'Unexpected table size')
        return {'FE/players.db':players,'FE/teams.db':teams}, calls, specials, aliases

    @lru_cache(maxsize=4)
    def build(self, active, audio=True):
        files, calls, special, aliases = self.tables(active)
        for bank,source in self.headers.items():
            name = 'Sound/'+bank+'.hdr'
            files[name] = source.data
            if not audio or not calls:
                continue
            index = self.media[bank]['index']
            pa = bank == 'announcer'
            data = source.render(set(self.offsets),calls,special,index,pa,self.spare,aliases)
            self.check_header(bank,data,calls,special,aliases)
            files[name] = data
        return {k:bytes(v) for k,v in files.items()}

    def check_header(self,bank,data,calls,special,aliases):
        original = self.headers[bank]
        rebuilt = Speech(data)
        index = self.media[bank]['index']
        pa = bank == 'announcer'
        require(len(data)==len(original.data) and len(rebuilt.groups)==len(original.groups),'Audio layout changed')
        for j,((_,base,old),(_,after,table)) in enumerate(zip(original.groups,rebuilt.groups)):
            require(base==after and len(old)==len(table),'Audio cache changed size')
            players = len(table)>500
            if players:
                require(calls.keys() <= table.keys(),'Player lookup missing')
                for k in old.keys()-table.keys():
                    require(k in self.spare if pa else old[k][1]==0 and k not in self.offsets,
                            'Lost an active classic call')
            for k,entry in table.items():
                if players and k in calls:
                    style = ('goal' if j==5 else 'normal') if pa else STYLES[j]
                    key = calls[k]+'-'+style
                elif not players and k in special:
                    key = f'{special[k]}-team-{j if pa else j-13}'
                else:
                    source_id = k if players else aliases.get(k,k)
                    require(entry==old[source_id],'Unexpected classic audio change')
                    continue
                pos,size = index[key]
                require(entry[:2]==(pos,size) and pos%2048==0 and size>60 and
                        self.media[bank]['base']<=pos and pos+size<=self.media[bank]['length'],
                        'Invalid modern audio address')
