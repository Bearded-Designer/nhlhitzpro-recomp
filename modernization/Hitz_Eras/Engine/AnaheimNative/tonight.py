"""Check a local Anaheim setup, then forward tests to the regular native launcher."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
ENGINE = HERE.parent
KIT = ENGINE.parent
SURFACES = HERE / 'Anaheim-surfaces.json'
JOIN = KIT.parent / 'prepare_audio.py'
sys.path.insert(0, str(ENGINE))
try:
    import launch
    from eras_game import BANKS, MEDIA_SHA, STAMP
    from install import DEFAULT, EXE, XBE, check, is_link
    from lineup import digest
except (ImportError, OSError, ValueError) as exc:
    raise SystemExit(f'Extract the complete Test 06 kit and retry. {exc}') from exc


def destination(game, stock):
    return game.resolve().parent / ('Hitz Eras - Stock Audio' if stock else 'Hitz Eras')


def signature():
    return digest(launch.combined_patch())[:12]


# Exact formats emitted by banner.h and anaheim.h. Never copy arbitrary CSV text.
CUE_HEADER = b'elapsed_ms,frame,cue,advantage,demo,lights,forced,banner,selected_views,interval_ms,frames'
DRAW_HEADER = (b'frame,attempts,draw,width,height,triangles,gpu,combiner,depth,blend,left,top,right,bottom,'
               b'base_id,stage0,stage1,stage2,stage3,ribbon_id,ribbon_id_2,screen_id,ice_id')
CUE_ROW = re.compile(rb'(?:[0-9]{1,10},){2}(?:LIVE|PRESSURE|HOME GOAL|AWAY GOAL|POWER PLAY|TEAM INTRO|INTERMISSION)'
                     rb',(?:-1|0|1)(?:,[01]){4}(?:,[0-9]{1,10}){3}')
DRAW_ROW = re.compile(rb'(?:[0-9]{1,10},){9}[0-9]{1,10}(?:,(?:-?[0-9]{1,39}\.[0-9])?){4}'
                      rb'(?:,(?:[0-9A-F]{16})?){9}')
LIMIT = 2 * 1024 * 1024


def reports(data):
    if any(not folder.is_dir() or is_link(folder) for folder in (data.parent, data)):
        return
    groups = (('cues', r'[0-9]{1,10}', 1, CUE_HEADER, CUE_ROW, 7200),
              ('draws', r'[0-9]{1,10}_[0-9]{1,10}', 4, DRAW_HEADER, DRAW_ROW, 4096))
    for kind, numbers, count, header, pattern, max_rows in groups:
        candidates = []
        for p in data.glob('anaheim_' + kind + '_*.csv'):
            if (re.fullmatch('anaheim_' + kind + '_' + numbers + r'\.csv', p.name)
                    and p.is_file() and not is_link(p)):
                info = p.stat()
                if info.st_nlink == 1 and info.st_size <= LIMIT:
                    candidates.append((info.st_mtime_ns, p))
        for _, path in sorted(candidates, reverse=True)[:count]:
            with path.open('rb') as src:
                content = src.read(LIMIT + 1)
            lines = content.replace(b'\r\n', b'\n').split(b'\n')
            if (len(content) <= LIMIT and 3 <= len(lines) <= max_rows + 2
                    and lines[0] == header and lines[-1] == b''
                    and all(pattern.fullmatch(line) for line in lines[1:-1])):
                yield path.name, content


def diagnostics(data):
    files = list(reports(data))
    if not files:
        print('No valid Anaheim reports yet. Run a test, press F9 and close the game first.')
        return
    summary = (f'Current kit patch signature {signature()}\n'
               'Most recent reports by file modification time. They may span multiple sessions.\n')
    for index in range(1, 1000):
        path = data / f'Anaheim-diagnostics-{index:03d}.zip'
        try:
            archive = zipfile.ZipFile(path, 'x', zipfile.ZIP_DEFLATED)
        except FileExistsError:
            continue
        with archive:
            archive.writestr('Summary.txt', summary)
            for name, content in files:
                archive.writestr(name, content)
        print(f'Saved {len(files)} local CSV report(s) in {path}. No images or uploads.')
        return path
    print('Move older diagnostics ZIPs aside and try again.')


def cached(dest, key):
    exe = dest / f'HitzEras-F1-{key}.exe'
    if not exe.is_file():
        return False
    stamp = HERE / 'Native' / 'work' / (key + '.sha256')
    try:
        check(exe, stamp.read_text().strip())
    except (OSError, ValueError) as exc:
        raise ValueError(f'Cannot verify {exe}. Restore its original build cache or move '
                         'only this generated EXE aside for a rebuild.') from exc
    return True


def probe(*args):
    try:
        return subprocess.check_output(args, stderr=subprocess.DEVNULL, text=True,
                                       errors='replace', timeout=10).strip()
    except (OSError, subprocess.SubprocessError):
        return ''


def tool_issues():
    if os.name != 'nt':
        yield 'Use a Windows PC for the game.'
        return
    if (sys.version_info[:2] != (3, 12) or sys.maxsize < 2**32
            or any(importlib.util.find_spec(m) is None for m in ('venv', 'ensurepip'))):
        yield 'Install 64-bit Python 3.12 including venv, pip and the Python launcher.'
    if not shutil.which('git') or not probe('git', '--version'):
        yield 'Install Git for Windows on PATH. Reopen the launcher.'
    if not shutil.which('cmake') or 'Visual Studio 17 2022' not in probe('cmake', '--help'):
        yield 'Install CMake on PATH with the Visual Studio 17 2022 generator (3.21+).'
    programs = Path(os.environ.get('ProgramFiles(x86)', r'C:\Program Files (x86)'))
    vswhere = programs / 'Microsoft Visual Studio' / 'Installer' / 'vswhere.exe'
    if not probe(str(vswhere), '-latest', '-products', '*', '-version', '[17.0,18.0)',
                 '-requires', 'Microsoft.VisualStudio.Component.VC.Tools.x86.x64',
                 '-property', 'installationPath'):
        yield 'Check Visual Studio 2022 in Visual Studio Installer. Add Desktop development with C++ (x64).'
    kits = programs / 'Windows Kits' / '10'
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\Microsoft\Windows Kits\Installed Roots') as key:
            kits = Path(winreg.QueryValueEx(key, 'KitsRoot10')[0])
    except (OSError, ImportError):
        pass
    if not all((kits / name).is_file() for name in (
            'Include/10.0.26100.0/um/Windows.h', 'Include/10.0.26100.0/um/d3d11.h',
            'Lib/10.0.26100.0/um/x64/d3d11.lib')):
        yield 'Verify Windows SDK 10.0.26100 in Visual Studio Installer > Individual components.'


def can_join():
    return (KIT.name == 'Hitz_Eras' and JOIN.is_file()
            and any((ENGINE / 'Content').glob('*.extra.part00')))


def package(stock):
    files = ('play_eras.py build_f1.py arena.py picker.html line_editor.css line_editor.js stats.js '
             'Graphics.ini league.csv changes.csv depth.txt season.json mapper.html scan_rinks.py '
             'AnaheimNative/Review-Draws.html')
    for name in files.split():
        if not (ENGINE / name).is_file():
            raise ValueError(f'Missing Engine/{name}. Extract the full ZIP.')
    media = ENGINE / 'Content' / 'media.json'
    check(media, MEDIA_SHA)
    info = json.loads(media.read_bytes())
    if not stock:
        for bank in BANKS:
            extra = media.parent / (bank + '.extra')
            if not extra.is_file():
                hint = ('Run the audio join option in this menu.' if can_join()
                        else 'Re-extract the full ZIP including Engine/Content.')
                raise ValueError(f'Missing {extra.name}. {hint} Or use --stock-audio.')
            check(extra, info[bank]['extra'])
    return info['originals']


def source(game, originals):
    if not (game / EXE).is_file():
        raise ValueError(f'Choose the clean US folder containing {EXE} with G or --game.')
    files = game / 'game_files'
    check(files / 'default.xbe', XBE)
    for name, expected in originals.items():
        check(files / ('FE' if name.endswith('.db') else 'Sound') / name, expected)


def mapping(opts):
    if opts.ribbon_id:
        return 'Using explicit ribbon IDs.'
    if opts.no_surfaces:
        return 'Surface changes disabled for this run.'
    if not opts.surfaces and not SURFACES.exists():
        return 'No surface map yet. Lighting and reports still work.'
    roles = launch.read_surfaces(opts.surfaces or SURFACES)
    return 'Checked surface settings for ' + ', '.join(sorted(roles))


def readiness(game, stock, opts):
    """Read only. Detection problems here never lock the user out of the launcher."""
    dest = destination(game, stock)
    print('Clean game  ', game)
    print('Working copy', dest)
    print('Surface file', opts.surfaces or SURFACES)
    issues = []
    try:
        key = signature()
        if cached(dest, key):
            print('Verified cached build', key, '- compiler checks skipped.')
        else:
            print('First build needs internet for pinned sources and tools. Allow time and disk space.')
            issues.extend(tool_issues())
    except (OSError, ValueError) as exc:
        issues.append(str(exc))
    try:
        print(mapping(opts))
    except (OSError, ValueError) as exc:
        issues.append(f'{exc} Review the surface file or use --no-surfaces.')
    try:
        # Once staged, Test 06 verifies the working audio itself at launch.
        originals = package(stock or (dest / STAMP).is_file())
        print('Test 06 package checked.')
        source(game, originals)
        print('US executable found. Verified XBE and original databases and audio.')
    except (OSError, ValueError) as exc:
        issues.append(str(exc))
    for note in issues:
        print('  CHECK -', note)
    if not issues:
        print('Local checks passed. The game launcher still verifies the working copy.')
    return not issues


def command(game, flags, capture):
    args = [sys.executable, str(HERE / 'launch.py'), '--game', str(game),
            '--effects', 'both', '--draw-report']
    if capture:
        args.extend(['--capture', '--no-surfaces'])
    else:
        args.append('--broadcast')
    if '--match' not in flags and '--picker' not in flags:
        args.extend(['--match', 'M-TOR', 'M-ANA'])
    return args + [arg for arg in flags if arg != '--picker']


def run(game, flags, capture):
    data = destination(game, '--stock-audio' in flags) / 'data'
    if (game / EXE).is_file():
        print('Private reports go in', data)
    if '--match' not in flags and '--picker' not in flags:
        print("Select Toronto '27 away and Anaheim '27 home in a fresh Exhibition.")
    if capture:
        print('Capture saves many private BMPs under rink_capture and may cause hitches.')
        print('Press F9 from two angles during one Exhibition, then exit the game.')
    else:
        if '--picker' in flags:
            print('Choose modern Anaheim at home with Lighting + crowd. Match the teams in Exhibition.')
        print('F6 lighting | F8 home goal | Ctrl+7 demo | Ctrl+0 clear | F9 frame report')
    print('Close the game and picker to return.' if '--picker' in flags else
          'Close the game to return.', flush=True)
    return subprocess.call(command(game, flags, capture))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False,
        epilog='Other options pass through to Anaheim-F1. Run launch.py --help for the full list.')
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument('--check', action='store_true', help='Read-only setup check, then exit.')
    actions.add_argument('--play', action='store_true', help='Start the regular Anaheim test directly.')
    actions.add_argument('--capture', action='store_true', help='Capture one Toronto at Anaheim test directly.')
    parser.add_argument('--game', type=Path, default=DEFAULT)
    parser.add_argument('--picker', action='store_true', help='Use the browser picker for normal tests.')
    surfaces = parser.add_mutually_exclusive_group()
    surfaces.add_argument('--no-surfaces', action='store_true', help='Ignore local surface settings.')
    surfaces.add_argument('--surfaces', type=Path, help='Use this surface map for normal play.')
    surfaces.add_argument('--ribbon-id', type=launch.ribbon_id, action='append', help=argparse.SUPPRESS)
    opts, flags = parser.parse_known_args(argv)
    ribbons = opts.ribbon_id or []
    if len(ribbons) > 2 or len(ribbons) != len(set(ribbons)):
        parser.error('Supply up to two distinct measured ribbon IDs.')
    normal = flags.copy()
    if opts.picker and '--match' in flags:
        parser.error('Choose --match or --picker.')
    if opts.picker:
        normal.append('--picker')
    if opts.no_surfaces:
        normal.append('--no-surfaces')
    if opts.surfaces:
        normal.extend(['--surfaces', str(opts.surfaces)])
    for ident in ribbons:
        normal.extend(['--ribbon-id', ident])
    game = opts.game
    if game.name.lower() == 'game_files':
        game = game.parent
    stock = '--stock-audio' in flags
    if opts.check:
        return int(not readiness(game, stock, opts))
    if opts.play or opts.capture:
        return run(game, flags if opts.capture else normal, opts.capture)
    print('HITZ ERAS  /  ANAHEIM     Offline Exhibition only')
    print('Close the game first. Extract the whole ZIP to a short writable folder.')
    readiness(game, stock, opts)
    while True:
        print('\n1  Play with event banner and reports     2  Capture Toronto at Anaheim')
        print('3  Open Review-Draws                     4  Run Map-Rinks (may download Pillow)')
        print('5  Open private data folder              6  Play without mapped surfaces')
        print('7  Save local diagnostics ZIP (CSV reports only)')
        print('G  Choose original game folder           C  Check again       Q  Quit')
        if can_join():
            print('A  Join split audio from source checkout')
        action = input('Choose > ').strip().upper()
        try:
            if action in ('Q', '0'):
                return 0
            if action == 'G' or (action in ('1', '2', '4', '6') and not (game / EXE).is_file()):
                value = input(f'Paste original folder containing {EXE} (blank cancels) > ').strip().strip('"')
                if not value:
                    continue
                path = Path(value)
                if path.name.lower() == 'game_files':
                    path = path.parent
                if not (path / EXE).is_file():
                    print('No original executable there. Selection unchanged.')
                    continue
                game = path.resolve()
            if action in ('G', 'C'):
                readiness(game, stock, opts)
            elif action in ('1', '2', '6'):
                plain = flags + ['--no-surfaces'] + (['--picker'] if opts.picker else [])
                options = {'1': normal, '2': flags, '6': plain}
                run(game, options[action], action == '2')
            elif action == '3':
                os.startfile(HERE / 'Review-Draws.html')
            elif action == '4':
                subprocess.call([sys.executable, str(ENGINE / 'scan_rinks.py'), '--game', str(game)])
            elif action == '5':
                data = destination(game, stock) / 'data'
                if data.is_dir():
                    os.startfile(data)
                else:
                    print('After the first test look in', data)
            elif action == '7':
                diagnostics(destination(game, stock) / 'data')
            elif action == 'A' and can_join():
                subprocess.call([sys.executable, str(JOIN)])
        except OSError as exc:
            print('Could not open selection.', exc)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (KeyboardInterrupt, EOFError):
        print('Closed.')
