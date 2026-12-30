"""Build and launch the optional Anaheim profile with the existing Test 06 picker."""
import argparse
import json
import os
import re
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ENGINE = HERE.parent


def added_file(name, text):
    """A plain-text Git addition. Keep the editable source in this folder."""
    path = 'native/src/' + name
    lines = text.splitlines()
    return (f'diff --git a/{path} b/{path}\nnew file mode 100644\n'
            f'--- /dev/null\n+++ b/{path}\n@@ -0,0 +1,{len(lines)} @@\n'
            + ''.join('+' + line + '\n' for line in lines))


def combined_patch():
    """Apply Test 06 first, then our deltas. Normalize CRLF on Windows."""
    def read(path):
        return path.read_text(encoding='utf-8').rstrip('\n') + '\n'

    shader = ''.join(json.dumps(line) + '\n' for line in
                     read(HERE / 'lighting.hlsl').splitlines(keepends=True))
    return (read(ENGINE / 'Native' / 'eras.patch')
            + read(HERE / 'bridge.patch')
            + added_file('anaheim.h', read(HERE / 'anaheim.h'))
            + added_file('anaheim_ribbon.h', read(HERE / 'ribbon.h'))
            + added_file('anaheim_strip.inc', read(HERE / 'ribbon_d3d11.inc'))
            + added_file('anaheim_lighting.inc', shader)).encode('utf-8')


def prepare(root):
    from install import is_link
    folder = root / 'Native'
    folder.mkdir(exist_ok=True)
    if is_link(folder):
        raise ValueError('Unexpected link in Anaheim build folder.')
    patch = folder / 'eras.patch'
    data = combined_patch()
    if patch.exists() and not is_link(patch) and patch.read_bytes() == data:
        return
    # Publish a complete file, including when two launchers start together.
    with tempfile.NamedTemporaryFile(dir=folder, delete=False) as tmp:
        tmp.write(data)
    Path(tmp.name).replace(patch)


def ribbon_id(value):
    if not re.fullmatch('[A-Fa-f0-9]{16}', value) or int(value, 16) in (0, 2**64 - 1):
        raise argparse.ArgumentTypeError('Supply the measured 16 hex digits of a dedicated ribbon.')
    return value.upper()


def lighting_profile(path):
    """Compact integers only. Never splice imported settings into compiled code."""
    if path.stat().st_size > 64000:
        raise ValueError('Lighting file must be smaller than 64 kB.')
    doc = json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(doc, dict) or doc.get('schema') != 'anaheim.lights.v1':
        raise ValueError('Choose an Anaheim lighting export.')
    cues = doc.get('cues')
    if not isinstance(cues, dict):
        raise ValueError('Missing lighting cues.')
    parts = []
    for key in ('live', 'pressure', 'home', 'away'):
        row = cues.get(key)
        if not isinstance(row, dict) or not re.fullmatch(r'#[0-9a-fA-F]{6}', str(row.get('color'))):
            raise ValueError('Missing or invalid color for ' + key)
        duration, level = row.get('duration'), row.get('energy')
        if type(duration) not in (int, float) or not 1 <= duration <= 60:
            raise ValueError('Expected 1 to 60 seconds for ' + key)
        if type(level) not in (int, float) or not 0 <= level <= 1:
            raise ValueError('Expected wash between 0 and 1 for ' + key)
        parts.append(f"{row['color'][1:]}{round(1000 * duration):05d}{round(1000 * level):04d}")
    return ''.join(parts)


def main():
    p = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    p.add_argument('--reduced-motion', action='store_true',
                   help='Use a softer stationary Anaheim pattern.')
    p.add_argument('--cues', type=Path, metavar='LIGHTS_JSON',
                   help='Use colors and event lighting envelopes from the 3D preview.')
    p.add_argument('--ribbon-id', type=ribbon_id, action='append', default=[], metavar='HEX16',
                   help='Light a measured ribbon by pixel ID. Repeat once for a second strip.')
    p.add_argument('--draw-report', action='store_true',
                   help='Enable one local draw metadata report per F9 press.')
    p.add_argument('--export-patch', type=Path, metavar='FILE',
                   help='Write a new combined patch only, without starting the game.')
    opts, rest = p.parse_known_args()
    if len(opts.ribbon_id) > 2 or len(set(opts.ribbon_id)) != len(opts.ribbon_id):
        p.error('Supply up to two distinct measured ribbon IDs.')
    if opts.export_patch:
        if rest or opts.cues:
            p.error('--export-patch takes only a new file path.')
        with opts.export_patch.open('xb') as f:
            f.write(combined_patch())
        print('Wrote', opts.export_patch)
        return

    os.environ.pop('NHL_ERAS_ANA_CUES', None)
    if opts.cues:
        os.environ['NHL_ERAS_ANA_CUES'] = lighting_profile(opts.cues)
    sys.path.insert(0, str(ENGINE))
    import build_f1
    import play_eras
    if '--help' in rest or '-h' in rest:
        p.print_help()
        print('\nThe Test 06 options below also work. The native build is selected automatically.')
    else:
        if os.name != 'nt':
            raise OSError('Use Windows for the native launch. --export-patch also works offline.')
        prepare(HERE)
    # This process only. Redirect the unmodified builder's patch and cache root;
    # the picker, verified game staging, table rollback and restart logic stay shared.
    build_f1.HERE = HERE
    os.environ['NHL_ERAS_ANAHEIM'] = 'reduced' if opts.reduced_motion else 'show'
    for i, key in enumerate(('NHL_ERAS_RIBBON', 'NHL_ERAS_RIBBON_2')):
        os.environ.pop(key, None)
        if i < len(opts.ribbon_id):
            os.environ[key] = opts.ribbon_id[i]
    os.environ['NHL_ERAS_DRAW_REPORT'] = '1' if opts.draw_report else '0'
    sys.argv[1:] = ['--native', *rest]
    play_eras.main()


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('Picker closed.')
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.CalledProcessError) as error:
        raise SystemExit(f'Anaheim test stopped. {error}') from error
