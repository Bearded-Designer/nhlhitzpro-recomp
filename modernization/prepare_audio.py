"""Restore the two synthetic Eras extensions and optional local voice references."""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZipFile

BASE = Path(__file__).resolve().parent
CONTENT = BASE / "Hitz_Eras" / "Engine" / "Content"
REFS = BASE / "Hitz_ComfyUI_Overnight" / "References"


def restore(path, expected, chunks):
    if path.is_symlink():
        raise ValueError(f"Refusing to follow a symlink at {path}")
    if path.exists():
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Unexpected existing file. Move it aside first: {path}")
        print(f"Verified {path.name}")
        return
    digest = hashlib.sha256()
    temp = NamedTemporaryFile(dir=path.parent, suffix=".partial", delete=False)
    tmp = Path(temp.name)
    try:
        with temp:
            for block in chunks:
                digest.update(block)
                temp.write(block)
        if digest.hexdigest() != expected:
            raise ValueError(f"Missing or corrupt input for {path.name}")
        tmp.replace(path)
        print(f"Restored and verified {path.name}")
    finally:
        tmp.unlink(missing_ok=True)


def prepare(archive=None):
    media = json.loads((CONTENT / "media.json").read_bytes())
    for name in ("BaSpeech", "announcer"):
        target = CONTENT / (name + ".extra")
        parts = sorted(CONTENT.glob(target.name + ".part[0-9][0-9]"))
        restore(target, media[name]["extra"], (p.read_bytes() for p in parts))
    if archive:
        index = json.loads((REFS / "index.json").read_bytes())
        with ZipFile(archive) as kit:
            for tag in ("flow", "intro", "rush", "finish", "explain", "groan", "laugh", "pa", "home"):
                filename = tag + ".wav"
                member = "Hitz_ComfyUI_Overnight/References/" + filename
                if kit.getinfo(member).file_size > 2_000_000:
                    raise ValueError(f"Unexpected size for {filename}")
                restore(REFS / filename, index[tag]["sha256"], [kit.read(member)])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--references", type=Path, help="Path to your private Hitz_ComfyUI_Overnight.zip")
    prepare(parser.parse_args().references)
