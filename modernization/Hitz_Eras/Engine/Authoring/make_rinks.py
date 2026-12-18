"""Offline SVG to D3D11 texture compiler. Requires fontTools, librsvg-2 and the fonts below.
The launcher and game use the compiled DDS files. They never need this program.
"""
import base64, ctypes as C, ctypes.util, json, math, os, struct, sys, zlib
from functools import lru_cache
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
if Path(__file__).resolve().parent.name=='Authoring':
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from lineup import clubs, require
from rink import VENUES,ROLES,check_dds,place

ROOT=Path(__file__).resolve().parent
FONTS=Path(os.environ.get('RINK_FONTS','/usr/share/fonts/truetype/artifacts'))
SANS='montserrat/Montserrat_700Bold.ttf'
TALL='barlow-condensed/BarlowCondensed_700Bold.ttf'
BLOCK='oswald/Oswald_700Bold.ttf'
@lru_cache(None)
def font(f):
    face=TTFont(FONTS/f)
    return face.getGlyphSet(),face.getBestCmap(),face['OS/2'].sCapHeight

def lettering(value,x,y,w,h,col,f=TALL,tracking=.05,slant=0,edge='',stroke=0):
    # Convert to outlines before rasterizing so every platform sees the same lettering.
    gs,cmap,cap=font(f)
    letters=[gs[cmap[ord(c)]] for c in value]
    advance=sum(g.width for g in letters)+tracking*cap*(len(letters)-1)
    sx,sy=w/advance,h/cap
    pen=SVGPathPen(gs,ntos=lambda x:str(round(x,2)))
    off=x-w/2-slant*h/2
    for glyph in letters:
        glyph.draw(TransformPen(pen,(sx,0,slant*sy,-sy,off,y+h/2)))
        off+=(glyph.width+tracking*cap)*sx
    line=f' stroke="{edge}" stroke-width="{stroke}" stroke-linejoin="round"' if edge else ''
    return f'<path fill="{col}"{line} d="{pen.getCommands()}"/>'

def arc(value,upper,radius=414):
    s=value.upper()
    gs,cmap,cap=font(TALL)
    angle=min(146,10*len(s)+12)
    parts=[]
    units=[gs[cmap[ord(c)]].width/cap for c in s]
    gap=.17 if len(s)<19 else .11
    d=angle/(sum(units)+gap*(len(units)-1))
    start=-angle/2
    for c,u in zip(s,units):
        turn=start+d*u/2
        if c!=' ':
            text=lettering(c,0,(-radius if upper else radius),min(61,math.radians(d*u)*radius),66 if len(s)<22 else 57,'white')
            parts.append(f'<g transform="translate(512 512) rotate({turn if upper else -turn:.2f})">{text}</g>')
        start+=d*(u+gap)
    return ''.join(parts)
def circle(x,y,r,c,stroke='none',sw=0):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" stroke="{stroke}" stroke-width="{sw}"/>'
def rect(x,y,w,h,c):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}"/>'
def path(d,c):
    return f'<path d="{d}" fill="{c}"/>'
def star(x,y,r,c,n=5):
    pts=[]
    for j in range(2*n):
        t=math.pi*j/n
        z=r*(1 if j%2==0 else .46)
        pts.append('%.2f,%.2f'%(x+math.sin(t)*z,y-math.cos(t)*z))
    return path('M'+' '.join(pts)+'Z',c)
def icon(mark,x,y,k,p,a):
    # A collection of small original city emblems in a 300 by 150 field.
    d=''
    if mark=='peaks':
        d=path('M0 145 90 37 115 62 164 2 214 77 233 49 300 145Z',p)+path('M115 82 164 22 205 88 165 66 152 78 142 66Z',a)+path('M33 145 109 67 62 145M177 145 230 73 202 145',a)
    elif mark=='sunset':
        d=path('M41 119 A109 109 0 0 1 259 119Z',a)+path('M36 75H264V85H36ZM28 96H272V105H28Z','#fff')
        d+=path('M15 113 Q70 93 116 112T213 109Q245 100 285 113 Q250 110 208 125T114 126 Q70 112 15 122ZM41 134Q70 120 120 135T241 128Q184 162 120 146T41 144Z',p)
    elif mark=='bridge':
        d=path('M0 112H300V126H0ZM67 15H83V143H67ZM217 15H233V143H217Z',p)
        d+='<path d="M0 100Q40 95 75 27Q150 150 225 27Q256 93 300 100" fill="none" stroke="'+a+'" stroke-width="12"/>'
        for u,v in [(20,94),(40,81),(56,59),(98,59),(119,80),(141,88)]: d+=rect(u,v,6,28+83-v,p)+rect(294-u,v,6,111-v,p)
    elif mark=='falls':
        d=path('M10 47H119L105 144H65L78 65H10ZM135 40H265L294 19V66H254L234 139H203L202 62H171L168 140H122Z',p)
        d+=path('M11 14H139L176 29H12ZM182 136L189 71L196 135ZM41 134L65 84L55 134Z',a)
    elif mark=='oil':
        d=path('M150 0 Q236 84 202 123 Q150 175 98 123 Q64 84 150 0Z',p)+path('M121 71Q98 108 148 130Q83 120 121 71ZM53 91H80L91 113H31ZM247 91H220L209 113H269Z',a)
    elif mark in ['tower','needle']:
        d=path('M142 57H158L173 145H127ZM146 50V5H154V50ZM111 52H189L174 66H126Z',p)
        d+=path('M76 49Q150 17 224 49L196 56H104Z' if mark=='needle' else 'M115 49L121 36H179L185 49Z',a)
        for x1,h in [(30,22),(57,52),(83,64),(203,38),(229,57),(254,29)]: d+=rect(x1,145-h,20,h,p)
    elif mark=='city':
        for j,h in enumerate((24,60,40,74,104,67,121,79,45,89,56,36,29)):
            sx=16+j*21
            d+=rect(sx,144-h,18,h,p)
            if j in (4,6,9):d+=rect(sx+6,124-h,6,20,a)
    elif mark=='wave':
        d=path('M12 134C116 136 95 -32 260 28Q155 25 213 112Q233 132 293 133Z',p)+path('M81 130Q98 123 126 78Q120 116 99 130ZM131 132Q151 108 151 74Q178 117 169 132Z',a)
    elif mark=='storm':
        d=path('M0 77Q50 -5 216 32Q224 46 181 44Q106 46 88 100ZM300 73Q250 155 84 118Q76 104 119 106Q194 104 212 50Z',p)+circle(150,75,25,a)
    elif mark=='pines':
        for x1,sz in [(46,.64),(94,.9),(150,1),(209,.80),(253,.6)]:d+=f'<g transform="translate({x1} 145) scale({sz})">'+path('M0 -143 -38 -83 -19 -83 -51 -36 -27 -36 -55 0 55 0 27 -36 51 -36 19 -83 38 -83Z',p if x1==150 else a)+'</g>'
    elif mark=='crown':
        d=path('M45 29 107 76 150 9 193 76 255 29 219 116H81ZM84 125H216V142H84Z',p)+star(150,83,26,a)
    elif mark=='bell':
        d=path('M132 22V5H168V22Q214 26 215 71L235 111H65L85 71Q86 26 132 22ZM119 123H181Q150 160 119 123Z',p)+path('M152 34L131 73 155 79 142 111H160L170 70 148 65Z',a)
    elif mark=='music':
        d=path('M102 33L218 4V107H196V54L123 72V123H102Z',p)+circle(89,117,27,a)+circle(184,99,27,a)
    elif mark=='arch':
        d=path('M25 142Q150 -130 275 142H234Q150 -83 66 142Z',p)+star(150,100,34,a)
    elif mark=='bolt':
        d=path('M158 3H224L162 61H215L90 150L124 84H76Z',p)+path('M62 28H116L96 49H38ZM212 104H251L230 124H185Z',a)
    elif mark=='jet':
        d=path('M150 0L164 55 269 112 164 91 173 130 210 149H90L127 130 136 91 31 112 136 55Z',p)
        d+=star(70,46,18,a)+star(230,46,18,a)
    elif mark=='capitol':
        d=path('M148 0H152V20Q216 33 218 88H241V99H59V88H82Q84 33 148 20ZM41 134H259V146H41Z',p)
        for x1 in range(70,235,30): d+=rect(x1,103,12,27,p)
        d+=star(150,60,28,a)
    else:
        assert mark=='star'
        d=star(150,79,76,p)+star(150,79,45,a)+star(55,85,25,a)+star(245,85,25,a)
    return f'<g transform="translate({x} {y}) scale({k}) translate(-150 -75)">{d}</g>'
def crest(v):
    p,a='#'+v['primary'],'#'+v['accent']
    white='#ffffff'
    g=circle(512,512,506,white)+circle(512,512,497,p)+circle(512,512,478,a)+circle(512,512,463,p)
    g+=circle(512,512,355,a)+circle(512,512,339,white)+circle(512,512,317,white,p,6)
    g+=arc(v['name'],True)+arc(v['venue'],False)
    for xpos in (102,922): g+=star(xpos,512,35,white)+star(xpos,512,19,a)
    g+=icon(v['mark'],512,308,1,p,a)
    g+=path('M225 652 L785 652 L759 676 L250 676Z',a)+path('M226 648 L786 648 L797 638 L220 638Z',p)
    for delta,edge,sw in [(9,p,27),(0,a,22),(0,white,12),(0,'',0)]:
        g+=lettering(v['code'],512,511+delta,588,202,p,BLOCK,.038,.15,edge,sw)
    g+=lettering('26',446,730,62,43,p,TALL,.06)+star(512,730,25,p)+lettering('27',578,730,62,43,p,TALL,.06)
    return g

def panel(v,r):
    p,a='#'+v['primary'],'#'+v['accent']
    bg='#fff'
    if r=='expedia':
        bg='#ffe347'
        t=lettering('Expedia',511,117,630,100,'#152949',SANS,.0)
    elif r=='doordash':
        t=lettering('DOORDASH',512,129,797,92,'#e42c17',SANS,.02,-.04)
    elif r=='venue':
        msg=v['venue'].upper()
        t=lettering(msg,512,128,min(855,len(msg)*59),100 if len(msg)<20 else 78,p,BLOCK,.02)
        t+=rect(45,213,934,9,a)
    else:
        msg=v['partner']
        t=lettering(msg,512,115,min(901,len(msg)*70),106 if len(msg)<14 else 77,'#'+v['ink'],SANS,.005)
    return rect(0,0,1024,256,bg)+t
def boards(v):
    out=rect(0,0,2048,256,'#fff')
    for i,r in enumerate(('partner','expedia','venue','doordash')):
        out+=f'<g transform="translate({512*i} 46) scale(.5 .64)">'+panel(v,r)+'</g>'
        if i: out+=rect(512*i,16,3,223,'#c2ccd6')
    return out
def ribbon(v):
    p,a='#'+v['primary'],'#'+v['accent']
    g=rect(0,0,2048,256,p)
    for k in [0,1,2]:
        x=k*52
        g+=path(f'M{x} 0h30l70 128-70 128h-30l70-128Z',a)
        g+=path(f'M{2048-x} 0h-30l-70 128 70 128h30l-70-128Z',a)
    g+=lettering(v['name'].upper(),626,128,798,117,'#fff',TALL,.06,.12)
    g+=icon(v['mark'],1179,128,.90,'#fff',a)
    g+=lettering(v['code'],1586,102,331,106,'#fff',BLOCK,.07,.13)
    g+=lettering('FAREWELL SEASON' if v['code']=='CGY' else 'HOME ICE',1586,197,370,35,'#fff',SANS,.21)
    return g+rect(0,0,2048,9,a)+rect(0,247,2048,9,a)
def vector(v,role):
    w,h=ROLES[role]
    out=(crest(v) if role=='center' else boards(v) if role=='boards' else ribbon(v) if role=='ribbon' else panel(v,role))
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{out}</svg>'

# A premultiplied alpha mip chain keeps the perimeter clean at distance.
def api(lib,sym,ret,*params):
    fn=getattr(lib,sym)
    fn.restype=ret
    fn.argtypes=params
    return fn
ptr,integer=C.c_void_p,C.c_int
svg=C.CDLL(ctypes.util.find_library('rsvg-2'))
parse=api(svg,'rsvg_handle_new_from_data',ptr,C.c_char_p,C.c_size_t,ptr)
unref=api(svg,'g_object_unref',None,ptr)
pixbuf=api(svg,'rsvg_handle_get_pixbuf',ptr,ptr)
pixels=api(svg,'gdk_pixbuf_get_pixels',ptr,ptr)
stride=api(svg,'gdk_pixbuf_get_rowstride',integer,ptr)
rows=api(svg,'gdk_pixbuf_get_height',integer,ptr)
columns=api(svg,'gdk_pixbuf_get_width',integer,ptr)
channels=api(svg,'gdk_pixbuf_get_n_channels',integer,ptr)
def raster(s):
    import numpy as np
    raw=s.encode()
    handle=parse(raw,len(raw),None)
    require(handle,'Invalid SVG')
    buf=pixbuf(handle)
    require(buf,'Render failed')
    w,h=columns(buf),rows(buf)
    require(stride(buf)==w*4 and channels(buf)==4,'Bad pixel layout')
    rgba=np.frombuffer(C.string_at(pixels(buf),w*h*4),dtype=np.uint8).reshape(h,w,4)
    unref(buf)
    unref(handle)
    return rgba

def game_file(rgba):
    import numpy as np
    h,w,depth=rgba.shape
    mips=max(w,h).bit_length()
    out=bytearray(struct.pack('<4s31I', b'DDS ',124,0x2100f,h,w,w*4,0,mips,*([0]*11),
                              32,0x41,0,32,0xff0000,0xff00,0xff,0xff000000,0x401008,0,0,0,0))
    for step in range(mips):
        out+=rgba[:,:,[2,1,0,3]].tobytes()
        if w==h==1: break
        div=min(h,2)*min(w,2)
        dw,dh=max(1,w//2),max(1,h//2)
        def box(a):
            return a.reshape(dh,h//dh,dw,w//dw,-1).sum(axis=(1,3),dtype=np.uint32)
        if rgba[:,:,3].min()==255:
            rgba=((box(rgba)+div//2)//div).astype(np.uint8)
        else:
            alpha=rgba[:,:,3:4].astype(np.uint32)
            total=box(alpha)
            rgb=(box(rgba[:,:,:3]*alpha)+total//2)//np.maximum(total,1)
            rgba=np.concatenate([rgb,(total+div//2)//div],axis=2).astype(np.uint8)
        w,h=dw,dh
    return bytes(out)

def png(rgba):
    def chunk(tag,raw):
        return struct.pack('>I',len(raw))+tag+raw+struct.pack('>I',zlib.crc32(tag+raw))
    h,w,_=rgba.shape
    ihdr=struct.pack('>IIBBBBB',w,h,8,6,0,0,0)
    data=b''.join(b'\0'+row.tobytes() for row in rgba)
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',ihdr)+chunk(b'IDAT',zlib.compress(data,6))+chunk(b'IEND',b'')
def entries():
    roster=clubs()
    for c,v in VENUES.items():
        yield dict(**v,name=roster[c][0]['club'])
def make(where,only=None):
    deck=[]
    for v in entries():
        code=v['code']
        if only and code not in only: continue
        print(code,v['venue'],flush=True)
        item=v.copy()
        for r,(w,h) in ROLES.items():
            sub='Shared' if r in ('expedia','doordash') else code
            folder=where/'Rinks'/sub
            file=folder/(r+'.dds.z')
            if sub=='Shared' and file.exists() and deck: continue
            folder.mkdir(parents=True,exist_ok=True)
            drawing=vector(v,r)
            bitmap=raster(drawing)
            payload=check_dds(game_file(bitmap),r)
            file.write_bytes(zlib.compress(payload,6))
            if r in ('center','boards','ribbon'):
                mini=drawing.replace(f'width="{w}" height="{h}"',f'width="{w//2}" height="{h//2}"')
                image=png(raster(mini))
                item[r]='data:image/png;base64,'+base64.b64encode(image).decode()
                if code in ('ANA','SEA','TBL','TOR','VGK'):
                    (where/(code+'_'+r+'.png')).write_bytes(image)
        deck.append(item)
    (where/'deck.json').write_text(json.dumps(deck,separators=(',',':')),encoding='utf-8')
if __name__=='__main__':
    make(Path(sys.argv[1]),sys.argv[2:])
