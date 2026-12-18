"""Check the shipped Eras audio and the optional voice catalog without a game install."""
import json
import struct
from pathlib import Path

from eras import BANKS
from eras_game import MEDIA_SHA
from lineup import EXTRAS, clubs, digest, require
from speech import STYLES, ceil2k, verify_wav

HERE = Path(__file__).resolve().parent
PA = ('normal', 'goal')


def player_slots():
    return {f'{code}-{i:02d}': p for code, roster in clubs().items()
            for i, p in enumerate(roster)}


def check_catalog(players, slots):
    require(players.keys() == slots.keys(), 'Voice kit and Eras roster slots differ')
    for key, p in slots.items():
        entry = players[key]
        info = [p['first'], p['last'], int(p['number']), p['position']]
        require(entry['info'] == info, f'{key} should be {info}, found {entry["info"]}')
        # Check the authored defaults. Local pronunciation overrides live outside the catalog.
        last = p['last']
        full = p['first'] + ' ' + last
        calls = dict(name=last, by='By ' + last, by2='By ' + last + '!', up=last + '!',
                     to='To ' + last, now='Now ' + last, full=full, normal=full, goal=full + '!')
        require(entry['calls'] == calls, f'{key} has mismatched scripts for {full}')


def check_extensions(content, media):
    slots = player_slots()
    for bank in BANKS:
        info = media[bank]
        styles, team_count = (PA, 5) if bank == 'announcer' else (set(STYLES), 7)
        expected = {f'{slot}-{style}' for slot in slots for style in styles}
        expected.update(f'{code}-team-{i}' for code in EXTRAS for i in range(team_count))
        different = expected.symmetric_difference(info['index'])
        require(not different, f'{bank} missing or unexpected calls: {sorted(different)[:10]}')

        extra = (content / (bank + '.extra')).read_bytes()
        require(len(extra) == info['length'] - info['base'] and digest(extra) == info['extra'],
                f'{bank} extension size or hash mismatch')
        cursor = info['base']
        for key, (pos, size) in sorted(info['index'].items(), key=lambda item: item[1][0]):
            offset = pos - info['base']
            require(pos == cursor and pos % 2048 == 0 and 60 < size <= len(extra) - offset,
                    f'{key} has an invalid or overlapping address in {bank}')
            clip = extra[offset:offset + size]
            try:
                verify_wav(clip)
            except ValueError as exc:
                raise ValueError(f'{bank} {key}: {exc}') from exc
            # Each ADPCM block stores its first PCM sample. Ignore padding after the fact count.
            frames = struct.unpack_from('<I', clip, 48)[0]
            blocks = (frames + 63) // 64
            samples = [v for v, in struct.iter_unpack('<h34x', clip[60:60 + 36 * blocks])]
            require(max(samples) != min(samples), f'{bank} {key} has flat block predictors')
            cursor += ceil2k(size)
        require(cursor == info['length'], f'Unindexed audio at end of {bank}')
        print(f'Checked {len(expected):,} calls in {bank}.')


if __name__ == '__main__':
    content = HERE / 'Content'
    manifest = (content / 'media.json').read_bytes()
    require(digest(manifest) == MEDIA_SHA, 'Unexpected Eras speech manifest')
    catalog = HERE.parents[1] / 'Hitz_ComfyUI_Overnight' / 'Players.json'
    slots = player_slots()
    check_catalog(json.loads(catalog.read_bytes()), slots)
    print(f'Checked {len(slots)} player slots against the voice kit.')
    check_extensions(content, json.loads(manifest))
