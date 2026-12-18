"""Build the offline inspection page from the same graphics as the renderer pack."""
import json, random
from pathlib import Path
from make_rinks import raster,png,ROOT

def arena():
    rng=random.Random(222)
    d='''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="1400" height="744" viewBox="0 0 1400 744" role="img" aria-label="Rink layout illustration">
<defs>
<linearGradient id="ice" x1="0" y1="0" x2=".18" y2="1">
<stop stop-color="#b6d1df"/><stop offset=".17" stop-color="#e7f1f7"/><stop offset=".5" stop-color="#f7fbff"/><stop offset=".85" stop-color="#ebf6fb"/><stop offset="1" stop-color="#c4d8e3"/></linearGradient>
<linearGradient id="rail" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#ffffff"/><stop offset=".5" stop-color="#9bbed0"/><stop offset="1" stop-color="#f5f8ff"/></linearGradient>
<radialGradient id="night" r=".61"><stop stop-color="#46617b"/><stop offset="1" stop-color="#070f19"/></radialGradient>
<pattern id="net" width="4" height="4" patternUnits="userSpaceOnUse"><path d="M0 0H4V4" fill="none" stroke="#57728b" stroke-width=".85"/></pattern>
<clipPath id="surface"><rect x="100" y="117" width="1200" height="510" rx="168"/></clipPath>
<g id="dot" stroke="#c84d5a" fill="none" stroke-width="1.75">
<circle r="90"/><circle r="6" fill="#ca3748"/>
<path d="M-12 -2V-10H-36 M-12 2V10H-36 M12 -2V-10H36 M12 2V10H36 M-17 88v13M17 88v13M-17 -88v-13M17 -88v-13"/>
</g>
<g id="zone">
<path d="M166 139V604M100 288L166 318M100 456L166 426" stroke="#ce4e5d" fill="none" stroke-width="1.8"/>
<path d="M166 348H194 Q218 372 194 396H166Z" stroke="#ca4857" fill="#7cc9e5" stroke-width="2"/>
<path d="M165 353H153 Q141 355 141 366V378Q142 391 158 391H165Z" fill="#fff" stroke="#d53b48" stroke-width="3"/>
<rect x="145" y="355" width="18" height="34" fill="url(#net)"/>
<use xlink:href="#dot" x="286" y="240"/><use xlink:href="#dot" x="286" y="504"/>
<path d="M550 108V636" stroke="#27609a" stroke-width="6"/>
<circle cx="580" cy="240" r="6" fill="#ce4d5b"/><circle cx="580" cy="504" r="6" fill="#ce4d5b"/>
</g>
</defs>
<rect width="1400" height="744" fill="url(#night)"/>'''
    for j in range(1,14):
        m=j*11+19
        d+=f'<rect x="{100-m}" y="{117-m}" width="{1200+m*2}" height="{510+m*2}" rx="{168+m}" stroke="#607b92" stroke-width="6" opacity=".27" stroke-dasharray="6 4" fill="none"/>'
    d+='''
<rect x="75" y="92" width="1250" height="560" rx="193" stroke="%%ACCENT%%" stroke-width="4" fill="#131e29"/>
<rect x="85" y="102" width="1230" height="540" rx="183" fill="url(#rail)"/>
<rect x="96" y="113" width="1208" height="518" rx="172" fill="#ffb916"/>
<rect x="100" y="117" width="1200" height="510" rx="168" fill="url(#ice)"/>
<g clip-path="url(#surface)">
<use xlink:href="#zone"/><use xlink:href="#zone" transform="translate(1400 0) scale(-1 1)"/>
<path d="M700 108V636" stroke="#c52c44" stroke-width="6"/><path d="M700 108V636" stroke="#fff" stroke-width="2" stroke-dasharray="6 6"/>
<circle cx="700" cy="372" r="90" fill="none" stroke-width="2" stroke="#245189"/>
<path d="M640 627a60 60 0 0 1 120 0" stroke-width="2" stroke="#c33447" fill="none"/>
<image x="615" y="287" width="170" height="170" xlink:href="%%CENTER%%" opacity=".94"/>'''
    # Mirror the four small neutral-zone ads for a TV-facing camera.
    for i,(x,y) in enumerate(((626,188),(774,188),(626,554),(774,554))):
        d+=f'<svg x="{x-53}" y="{y-17}" width="106" height="34" viewBox="{i*256+6} 23 244 82" preserveAspectRatio="none" overflow="hidden" opacity=".7"><image xlink:href="%%BOARDS%%" width="1024" height="128"/></svg>'
    for colour in ('#6e9ab7','#ffffff'):
        lines=[]
        for _ in range(720):
            x,y=rng.randrange(50,1350),rng.randrange(78,650)
            p,q=rng.randrange(-115,116),rng.randrange(-86,86)
            lines.append(f'M{x} {y} q{p//2+6} {q//2+9} {p} {q}')
        d+=f'<path d="{"".join(lines)}" stroke="{colour}" fill="none" stroke-width=".8" opacity="{.102 if colour!="#ffffff" else .42}"/>'
    d+='''
</g>
<rect x="246" y="5" width="908" height="96" rx="9" fill="#0a1520" stroke="#364964" stroke-width="3"/>
<image x="257" y="14" width="886" height="78" preserveAspectRatio="none" xlink:href="%%RIBBON%%"/>
<rect x="250" y="640" width="900" height="88" rx="9" fill="#0a1520" stroke="#364964" stroke-width="3"/>
<image x="260" y="649" width="880" height="70" preserveAspectRatio="none" xlink:href="%%BOARDS%%"/>
</svg>'''
    return d

def build(where,out):
    data=(where/'deck.json').read_text()
    deck=json.loads(data)
    scene=arena()
    (out/'Hitz_Arenas_26_27.html').write_text((ROOT/'arena_view.html').read_text().replace('/*CARDS*/[]',data).replace('<!--RINK-->',scene),encoding='utf-8')
    for v in deck:
        if v['code'] not in ('ANA','SEA','TOR'):continue
        img=scene.replace('%%ACCENT%%','#'+v['accent']).replace('%%BOARDS%%',v['boards']).replace('%%CENTER%%',v['center']).replace('%%RIBBON%%',v['ribbon'])
        (where/(v['code']+'_rink.png')).write_bytes(png(raster(img)))
if __name__=='__main__':
    import sys
    build(*map(Path,sys.argv[1:]))
