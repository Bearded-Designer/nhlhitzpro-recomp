"""Minimal data and I/O for the offline playback copy. Standard library only."""
import hashlib,json,os,secrets
from pathlib import Path
ROOT=Path(__file__).resolve().parent
MANIFEST=json.loads((ROOT/'Playback.json').read_bytes())
EVENTS=MANIFEST['events']
PACKS=MANIFEST['packs']
ALL_NAMES=set(MANIFEST['names'])
GAME=ALL_NAMES|set(EVENTS)
def sha(b):return hashlib.sha256(b).hexdigest()
def check(ok,reason):
    if not ok:raise ValueError(reason)
def atomic(p,data):
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_name('.'+p.name+'.'+secrets.token_hex(6))
    try:
        tmp.write_bytes(data)
        os.replace(tmp,p)
    finally:tmp.unlink(missing_ok=True)
