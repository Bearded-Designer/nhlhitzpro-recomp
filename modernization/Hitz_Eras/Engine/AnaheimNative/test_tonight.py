"""Portable launcher tests. No games, downloads, browser launches or compiler needed."""
import contextlib
import io
import os
import zipfile
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import tonight as t


class Launcher(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.game = Path(temp.name) / 'Clean US game'
        self.game.mkdir()
        (self.game / t.EXE).touch()
        self.out = io.StringIO()

    def invoke(self, *flags, choices=()):
        with contextlib.redirect_stdout(self.out), patch('builtins.input', side_effect=choices), \
                patch.object(t.subprocess, 'call', return_value=0) as call:
            self.code = t.main(['--game', str(self.game), *flags])
            return [args[0][0] for args in call.call_args_list]

    def test_normal(self):
        args, = self.invoke('--play', '--stock-audio', '--reduced-motion')
        self.assertEqual(args[args.index('--game') + 1], str(self.game))
        self.assertIn('--broadcast', args)
        self.assertIn('--draw-report', args)
        self.assertIn('--stock-audio', args)
        self.assertIn('--reduced-motion', args)
        self.assertNotIn('--capture', args)
        self.assertNotIn('--no-surfaces', args)
        self.assertEqual(args[args.index('--effects') + 1], 'both')
        self.assertEqual(args[args.index('--match'):][:3], ['--match', 'M-TOR', 'M-ANA'])
        self.assertIn('Hitz Eras - Stock Audio', self.out.getvalue())

    def test_capture_disables_surface_map(self):
        args, = self.invoke('--capture', '--surfaces', 'map.json')
        self.assertIn('--capture', args)
        self.assertIn('--draw-report', args)
        self.assertIn('--no-surfaces', args)
        self.assertNotIn('--surfaces', args)
        self.assertNotIn('--broadcast', args)
        self.assertEqual(args[args.index('--match'):][:3], ['--match', 'M-TOR', 'M-ANA'])

    def test_match_and_picker(self):
        for flag in ('--play', '--capture'):
            args, = self.invoke(flag, '--match', 'C-ANA', 'M-ANA')
            self.assertEqual(args.count('--match'), 1)
            self.assertEqual(args[-2:], ['C-ANA', 'M-ANA'])
        args, = self.invoke('--play', '--picker')
        self.assertNotIn('--match', args)
        self.assertNotIn('--picker', args)

    def test_menu_bypass_and_scanner(self):
        with patch.object(t, 'readiness', return_value=False):
            plain, scan, regular = self.invoke('--surfaces', 'map.json', choices=['6', '4', '1', 'q'])
        self.assertIn('--no-surfaces', plain)
        self.assertNotIn('map.json', plain)
        self.assertEqual(scan[1:], [str(t.ENGINE / 'scan_rinks.py'), '--game', str(self.game)])
        self.assertIn('map.json', regular)
        self.assertNotIn('--no-surfaces', regular)

    def test_surface_validation_and_check_only(self):
        path = self.game / 'Anaheim-surfaces.json'
        path.write_text('{}')
        with patch.object(t, 'SURFACES', path), patch.object(t, 'source'), \
                patch.object(t, 'tool_issues', return_value=[]), patch.object(t, 'signature', return_value='key'):
            self.assertEqual(self.invoke('--check', '--stock-audio'), [])
            self.assertEqual(self.code, 1)
            self.assertIn('--no-surfaces', self.out.getvalue())
            self.invoke('--check', '--stock-audio', '--no-surfaces')
            self.assertEqual(self.code, 0)
            path.write_text('{"schema":"anaheim.surfaces.v1","screen":"0123456789abcdef"}')
            self.invoke('--check', '--stock-audio')
            self.assertEqual(self.code, 0)
            self.assertIn('screen', self.out.getvalue())

    def test_local_bundle(self):
        data = t.destination(self.game, True) / 'data'
        data.mkdir(parents=True)
        cue = t.CUE_HEADER + b'\r\n0,1,POWER PLAY,-1,0,1,0,1,0,0,0\r\n'
        draw = t.DRAW_HEADER + b'\n' + b'1,' * 10 + b',,,,' + b'0123456789ABCDEF' + b',' * 8 + b'\n'
        (data / 'anaheim_draws_1_5.csv').write_bytes(b'bad header\n')
        (data / 'anaheim_cues_4.csv').write_bytes(cue + b'private text\n')
        (data / 'anaheim_cues_2.csv').write_bytes(cue + b'x' * t.LIMIT)
        (data / 'private.bmp').write_bytes(b'private image')
        (data / 'anaheim_cues_other.csv').write_bytes(cue)
        try:
            (data / 'anaheim_cues_3.csv').symlink_to(data / 'anaheim_cues_other.csv')
        except OSError:
            pass
        self.assertEqual(list(t.reports(data)), [])
        for kind, n, body in [('cues', 2, cue), ('draws', 5, draw)]:
            for i in range(n):
                number = str(100 - i) + ('_42' if kind == 'draws' else '')
                p = data / f'anaheim_{kind}_{number}.csv'
                p.write_bytes(body)
                os.utime(p, (2000000000 + i, 2000000000 + i))
        with patch.object(t, 'readiness'), patch.object(t, 'signature', return_value='example'):
            self.invoke('--stock-audio', choices=['7', '7', 'Q'])
        archives = sorted(data.glob('*.zip'))
        self.assertEqual(len(archives), 2)
        with zipfile.ZipFile(archives[0]) as z:
            self.assertEqual(z.namelist(), ['Summary.txt', 'anaheim_cues_99.csv'] +
                             [f'anaheim_draws_{i}_42.csv' for i in range(96, 100)])
            self.assertEqual(z.read('anaheim_cues_99.csv'), cue)
            self.assertNotIn(b'Clean US game', z.read('Summary.txt'))

    def test_toolchain_diagnostics(self):
        # Replace only this module's OS reference, leaving pathlib on the host.
        with patch.object(t, 'os') as windows, patch.object(t, 'probe', return_value=''), \
                patch.object(t.shutil, 'which', return_value=None), patch.dict('sys.modules', {'winreg': None}):
            windows.name = 'nt'
            windows.environ = {'ProgramFiles(x86)': str(self.game)}
            report = ' '.join(t.tool_issues())
            for expected in ('Git', 'CMake', 'Desktop development with C++', 'Windows SDK'):
                self.assertIn(expected, report)

    def test_cached_build(self):
        work = self.game / 'Native' / 'work'
        work.mkdir(parents=True)
        binary = self.game / 'HitzEras-F1-key.exe'
        with patch.object(t, 'HERE', self.game):
            self.assertFalse(t.cached(self.game, 'key'))
            binary.write_bytes(b'local example')
            with self.assertRaises(ValueError):
                t.cached(self.game, 'key')
            (work / 'key.sha256').write_text(t.digest(binary.read_bytes()))
            self.assertTrue(t.cached(self.game, 'key'))
            binary.write_bytes(b'changed')
            with self.assertRaises(ValueError):
                t.cached(self.game, 'key')


if __name__ == '__main__':
    unittest.main()
