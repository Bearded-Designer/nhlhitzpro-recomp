"""Exercise the launcher patch against pristine Git blobs, without a game install."""
import argparse
import ast
import csv
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from launch import ENGINE, HERE, combined_patch, prepare, ribbon_id, lighting_profile

sys.path.insert(0, str(ENGINE))
import build_f1


def read_source(pin, root, path):
    target = root / path
    target.parent.mkdir(exist_ok=True, parents=True)
    target.write_bytes(subprocess.check_output(
        ['git', '-C', pin, 'show', build_f1.VERSION + ':' + path]))


def test_shaders(root):
    tool = shutil.which('glslangValidator')
    if not tool:
        print('Skipped shader compilation. Put glslangValidator on PATH to enable it.')
        return
    src = root / 'native' / 'src'
    text = (src / 'backend_d3d11.c').read_text()
    block = text.split('static const char k_hlsl_aspect[] =\n', 1)[1]
    block = block.split(';\nstatic ID3D11Buffer', 1)[0]
    block = block.replace('#include "anaheim_lighting.inc"',
                          (src / 'anaheim_lighting.inc').read_text())
    shader = ''.join(ast.literal_eval(line) for line in block.splitlines() if line.strip())
    assert 'float3 orange' in shader
    (root / 'aspect.hlsl').write_text(shader)
    for stage, entry in [('vert', 'vs_a'), ('frag', 'ps_a'), ('frag', 'ps_o')]:
        subprocess.run([tool, '-D', '-V', '-S', stage, '-e', entry, '-o',
                        entry + '.spv', 'aspect.hlsl'], cwd=root, check=True)
    print('Three HLSL entry points compiled to SPIR-V.')


def test_helpers(root):
    import json
    profile = root / 'lights.json'
    sample = {'schema':'anaheim.lights.v1', 'cues':{}}
    for k in ('live', 'pressure', 'home', 'away'):
        sample['cues'][k] = dict(color='#1d6Ca8', duration=4.5, energy=.6)
    profile.write_text(json.dumps(sample))
    assert lighting_profile(profile) == '1d6Ca8045000600' * 4
    for bad in (float('nan'), 61, True, '2.0'):
        sample['cues']['home']['duration'] = bad
        profile.write_text(json.dumps(sample))
        try:
            lighting_profile(profile)
        except ValueError:
            continue
        raise AssertionError(bad)
    # The CLI accepts each measured ID once and no more than two.
    for ids, ok in ((['0123456789abcdef'], True),
                    (['0123456789abcdef', 'fedcba9876543210'], True),
                    (['0123456789abcdef', '0123456789ABCDEF'], False),
                    (['0123456789abcdef', 'fedcba9876543210', '1111111111111111'], False)):
        cmd = [sys.executable, HERE / 'launch.py', '--help']
        for ident in ids:
            cmd += ['--ribbon-id', ident]
        run = subprocess.run(cmd, capture_output=True, cwd=root)
        assert run.returncode == (0 if ok else 2), run.stderr
    assert ribbon_id('1234567890abcDeF') == '1234567890ABCDEF'
    for invalid in ('0'*16, 'f'*16, '0x1234567890abcd', '123', 'ABCDEF'*3):
        try:
            ribbon_id(invalid)
        except argparse.ArgumentTypeError:
            continue
        raise AssertionError(invalid)
    from launch import read_surfaces
    surfaces = root / 'surfaces.json'
    surfaces.write_text('{"schema":"anaheim.surfaces.v1","ice":"00000000deadbeef"}')
    assert read_surfaces(surfaces) == {'ice': '00000000DEADBEEF'}
    for fields in ('"ice":null', '"screen":"ffffffffffffffff"', '"glass":"1234567890abcdef"',
                   '"ice":"0123456789abcdef","ribbon2":"0123456789ABCDEF"',
                   '"ice":"0123456789abcdef","ice":"0123456789abcded"'):
        surfaces.write_text('{"schema":"anaheim.surfaces.v1",'+fields+'}')
        try:
            read_surfaces(surfaces)
        except ValueError:
            continue
        raise AssertionError(fields)
    exe = root / 'test'
    subprocess.run(['cc', '-std=c11', '-Wall', '-Wextra', '-Werror', '-Wno-unused-function',
                    '-Inative/src', HERE / 'test_native.c', '-o', exe, '-lm'], cwd=root, check=True)
    # Deliberately synthetic RIFF prefixes. Exercise the original cue dispatch.
    cues = ''
    for kind in range(1, 6):
        h = 2166136261
        for value in b'RIFF' + bytes([kind]) + bytes(123):
            h = ((h ^ value) * 16777619) & 0xffffffff
        cues += f'{kind * 128:08x}{h:08x}{kind}'
    (root / 'data').mkdir()
    for fx in ('off', 'crowd', 'lights'):
        run = subprocess.run([exe], check=False, cwd=root, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, text=True,
                             env=dict(os.environ, NHL_ERAS_FX=fx, NHL_ERAS_CUES=cues,
                                      NHL_ERAS_RIBBON='1234567890abcdef'))
        assert run.returncode == 0, run.stderr
        if fx == 'lights':
            assert '4096 of 4097 draws' in run.stderr and 'Could not create' in run.stderr
    report, = (root / 'data').glob('anaheim_draws_*.csv')
    with report.open(newline='') as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 4096 and rows[0]['attempts'] == '4097'
    assert rows[0]['left'] == '4.0' and rows[0]['bottom'] == '8.0'
    assert rows[0]['stage1'] == 'ABCDEF1234567890'
    assert rows[0]['base_id'] == '0000000000001234'
    assert rows[0]['ribbon_id'] == rows[0]['stage1'] and not rows[1]['ribbon_id']
    assert rows[0]['ribbon_id_2'] == rows[0]['stage2'] and not rows[1]['ribbon_id_2']
    assert rows[0]['screen_id'] == rows[0]['base_id'] and not rows[0]['ice_id']
    log, = (root / 'data').glob('anaheim_cues_*.csv')
    with log.open(newline='') as f:
        assert list(csv.DictReader(f))[0]['cue'] == 'LIVE'
    assert rows[1]['gpu'] == '1' and rows[1]['top'] == ''
    print('Profile, five cues, cooldown, fade, toggles, bounded reports, dual LED selection, home hold, away restraint, preset colors, manual controls, 24 s show, penalty carryover, banner, sheet, screen and binding fallback passed.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout', type=Path, help='Git repo containing the Test 06 pin')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for path in ('native/overrides/apu_xaudio2.c', 'native/overrides/kernel_file.c',
                     'native/src/backend_d3d11.c', 'native/ui/nhl_ui.h'):
            read_source(args.checkout, root, path)
        prepare(root)
        prepare(root)
        patch = root / 'Native' / 'eras.patch'
        assert patch.read_bytes() == combined_patch()
        # Ignore any enclosing worktree so the caller's checkout is never edited.
        subprocess.run(['git', 'init', '--quiet'], cwd=root, check=True)
        for flags in (['--check'], [], ['--check', '--reverse']):
            subprocess.run(['git', 'apply', *flags, patch], cwd=root, check=True)
        print('Applied and reverse-checked against', build_f1.VERSION)
        test_helpers(root)
        test_shaders(root)


if __name__ == '__main__':
    main()
