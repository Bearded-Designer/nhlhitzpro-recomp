"""Read the USA SpeechMan cache, allocate new Xbox WAVs and write a sparse delta."""
import struct
from collections import defaultdict
from pathlib import Path
from lineup import require, digest

STYLES=('by','by2','name','up','to','name','up','up','now','now','up','full','up')
def ceil2k(n): return (n+2047)//2048*2048

class Speech:
    def __init__(self,raw):
        self.data=bytearray(raw)
        require(raw.startswith(b'  SPEECHMAN HDR '),'Not a SpeechMan header')
        h=struct.unpack_from('<29I',raw,256)
        self.ql={}
        self.groups=[]
        for i in range(h[13]):
            pos,n=struct.unpack_from('<II',raw,h[12]+i*8)
            self.ql[i]=(h[15]+pos,struct.unpack_from(f'<{n}H',raw,h[15]+pos))
        for i in range(h[21]):
            rel,count,tag=struct.unpack_from('<IHH',raw,h[18]+h[19]+8*i)
            lookup=tag>>10 & 15
            ids=self.ql[lookup][1]
            require(len(ids)==count and list(ids)==sorted(set(ids)),'Invalid lookup')
            base=h[18]+h[22]+rel
            entries={k:struct.unpack_from('<III',raw,base+12*j) for j,k in enumerate(ids)}
            require(all(v[2]==0xcdcd003c for v in entries.values()),'Unknown audio header length')
            self.groups.append((lookup,base,entries))

    def free(self,wanted):
        # Reuse only sectors already owned by the 30 clubs' player names.
        # Menu, franchise, team and general commentary clips stay in place.
        blocks=[]
        for _,_,entries in self.groups:
            if len(entries)<500: continue
            for key,(pos,n,_) in entries.items():
                if key in wanted and n:
                    require(pos%2048==0 and n<200000,'Unexpected audio span')
                    blocks.append((pos,pos+ceil2k(n)))
        spans=[]
        for a,b in sorted(blocks):
            if spans and spans[-1][1]==a: spans[-1][1]=b
            else: spans.append([a,b])
        return spans

    def render(self,gameids,assignment,types,addresses,pa=False,unlisted=(),team_alias=None):
        out=self.data.copy()
        for lookup,(location,keys) in self.ql.items():
            relevant=[(j,base,entries) for j,(index,base,entries) in enumerate(self.groups) if index==lookup]
            is_player=len(keys)>500
            if is_player:
                # The PA cache has no silent spares. Reuse only keys absent from
                # every roster, lineup and lines table. Retain the default key.
                if pa:
                    spare=[k for k in unlisted if k in keys]
                else:
                    spare=[k for k in keys if k not in gameids and k!=9999 and
                           all(entries[k][1]==0 for j,b,entries in relevant)]
                needed=sorted(set(assignment)-set(keys))
                require(len(spare)>=len(needed),'No spare entries')
                keys=sorted((set(keys)-set(spare[:len(needed)]))|set(needed))
                struct.pack_into(f'<{len(keys)}H',out,location,*keys)
            for j,base,entries in relevant:
                for i,k in enumerate(keys):
                    new=None
                    if is_player and k in assignment:
                        style= ('goal' if j==5 else 'normal') if pa else STYLES[j]
                        new=f'{assignment[k]}-{style}'
                    elif not is_player and k in types:
                        new=f'{types[k]}-team-{j if pa else j-13}'
                    elif not is_player and team_alias and k in team_alias:
                        # The modern duplicate in an alternate slot gets the original club's
                        # team-name calls. Keep the original lookup key working too.
                        struct.pack_into('<III',out,base+12*i,*entries[team_alias[k]])
                        continue
                    if new:
                        pos,n=addresses[new]
                        struct.pack_into('<III',out,base+12*i,pos,n,0xcdcd003c)
                    else:
                        struct.pack_into('<III',out,base+12*i,*entries[k])
        return out

def verify_wav(buf):
    require(len(buf)>60 and buf[:4]==b'RIFF' and buf[8:16]==b'WAVEfmt ' and
            struct.unpack_from('<I',buf,4)[0]==len(buf)-8 and buf[52:56]==b'data' and
            struct.unpack_from('<HHI',buf,20)==(105,1,22050) and
            struct.unpack_from('<HHHH',buf,32)==(36,4,2,64) and
            buf[40:48]==b'fact\x04\0\0\0' and
            0<struct.unpack_from('<I',buf,48)[0]<=(len(buf)-60)//36*64 and
            struct.unpack_from('<I',buf,56)[0]==len(buf)-60 and (len(buf)-60)%1152==0 and
            max(buf[62::36])<=88 and max(buf[63::36])==0,'Malformed Xbox ADPCM clip')

def allocate(bank,wanted,clips,patch,pa=False):
    free=bank.free(wanted)
    changes=[];addresses={}
    files=list((Path(clips)/'pa' if pa else Path(clips)).glob('*.wav'))
    require(len(files)==(1497 if pa else 5187),'Unexpected audio file count')
    catalog=sorted(((p.stat().st_size,p) for p in files),key=lambda v:(-v[0],v[1].name))
    for size,p in catalog:
        buf=p.read_bytes()
        verify_wav(buf)
        full=ceil2k(size)
        slot=next((s for s in free if s[1]-s[0]>=full),None)
        require(slot is not None,'Not enough reclaimable name sectors')
        pos=slot[0];slot[0]+=full
        addresses[p.stem]=(pos,size)
        changes.append((pos,buf.ljust(full,b'\0')))
    # Coalesce writes, keep all other bytes identical.
    ranges=[]
    for pos,buf in sorted(changes):
        if ranges and pos==ranges[-1][0]+len(ranges[-1][1]):ranges[-1][1].extend(buf)
        else:ranges.append((pos,bytearray(buf)))
    with patch.open('wb') as dst:
        dst.write(struct.pack('<4sI',b'HNZ1',len(ranges)))
        for pos,data in ranges:
            dst.write(struct.pack('<II',pos,len(data)));dst.write(data)
    return addresses

def apply(data,patch):
    with patch.open('rb') as f:
        header,count=struct.unpack('<4sI',f.read(8))
        require(header==b'HNZ1','Bad patch')
        last=0
        for i in range(count):
            pos,size=struct.unpack('<II',f.read(8))
            require(last<=pos and size>0 and pos+size<=len(data),'Bad patch range')
            chunk=f.read(size);require(len(chunk)==size,'Truncated patch')
            data[pos:pos+size]=chunk
            last=pos+size
        require(not f.read(1),'Trailing patch data')
    return data

def validate(bank,after,original,mod,addresses,assignment,types,pa=False,unlisted=()):
    require(len(mod)==len(original) and len(bank.data)==len(after.data),'Size changed')
    require(original[:52492288 if pa else 132280320]==mod[:52492288 if pa else 132280320],'General speech changed')
    count=0
    for j,((lookup,base,entries),(l2,b2,new)) in enumerate(zip(bank.groups,after.groups,strict=True)):
        require((lookup,base)==(l2,b2) and len(entries)==len(new),'Cache size changed')
        for k,(pos,n,_) in new.items():
            if n: require(pos%2048==0 and pos+n<=len(mod) and mod[pos:pos+4]==b'RIFF','Bad WAV reference')
            key=None
            if len(new)>500 and k in assignment:
                style=('goal' if j==5 else 'normal') if pa else STYLES[j]
                key=f'{assignment[k]}-{style}'
            if len(new)<500 and k in types: key=f'{types[k]}-team-{j if pa else j-13}'
            if key:
                require(addresses[key]==(pos,n) and n>0,'Wrong player clip')
                count+=1
            else:
                require(new[k]==entries[k] and original[pos:pos+n]==mod[pos:pos+n],'Unrelated clip changed')
        for k in set(entries)-set(new):
            require((pa and k in unlisted) or entries[k][1]==0,'Dropped a protected clip')
            if pa:
                pos,n,_=entries[k]
                require(original[pos:pos+n]==mod[pos:pos+n],'Unused PA audio changed')
    require(count==(690*2+15 if pa else 690*13+21),'Incomplete player coverage')
    return count
