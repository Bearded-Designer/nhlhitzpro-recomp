"""Exercise resume and offline playback using tones, without ComfyUI, models or game files."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ERAS = HERE.parent / 'Hitz_Eras'


def check_playback(archive, tmp):
    # This process runs without site-packages or access to the recording kit's modules.
    with ZipFile(archive) as export:
        assert not any(name.endswith('ANA-00-name.wav') for name in export.namelist())
        export.extractall(tmp)
    folder = tmp / 'Hitz_Playback'
    sys.path.insert(0, str(folder))
    import play
    import game_audio
    engine = play.locate(ERAS)
    sys.path.insert(0, str(engine))
    from speech import verify_wav

    media = json.loads((engine / 'Content/media.json').read_bytes())
    event = play.EVENTS['react-1506']
    header = bytearray(event['header'] + 12)
    struct.pack_into('<III', header, event['header'], event['offset'], event['size'], 0xcdcd003c)
    banks, events, names = play.compile_calls('box', media, verify_wav, header)
    assert set(names) == {'ANA-00-up', 'ANA-00-normal', 'ANA-00-goal'}
    assert set(events) == {'react-1506'}
    changed = play.event_header(header, events)
    assert struct.unpack_from('<II', changed, event['header']) == events['react-1506']
    for key, (pos, size) in {**names, **events}.items():
        bank = 'announcer' if key.endswith(('-normal', '-goal')) else 'BaSpeech'
        offset = pos - media[bank]['length']
        assert offset >= 0 and offset % 2048 == 0
        clip = banks[bank][offset:offset + size]
        assert play.sha(clip) == game_audio.PLAYBACK['audio']['box/' + key]['encoded']
        verify_wav(clip)

    for frames in (0, 0xffffffff):
        bad = bytearray(clip)
        struct.pack_into('<I', bad, 48, frames)
        try:
            verify_wav(bad)
        except ValueError:
            continue
        raise AssertionError('Accepted an invalid Xbox WAV frame count')

    # An incomplete extraction should report both missing and corrupt calls.
    (folder / 'GamePacks/box/ANA-00-up.wav').unlink()
    next((folder / 'Cache/adpcm1').glob('ANA-00-normal_*.bin')).write_bytes(b'bad')
    with redirect_stdout(StringIO()) as log:
        _, _, names = play.compile_calls('box', media, verify_wav, header)
    assert set(names) == {'ANA-00-goal'}
    assert 'Skipped ANA-00-up' in log.getvalue() and 'Skipped ANA-00-normal' in log.getvalue()


def check_recording(kit):
    # Simulate the node installer, copying only public code and catalogs.
    nodes = kit / 'nodes'
    nodes.mkdir()
    for name in ('worker.py', 'overnight.py'):
        shutil.copyfile(HERE / 'Comfy/nodes' / name, nodes / name)
    for name in ('voices.py', 'game_audio.py', 'Players.json', 'Events.json', 'Scenes.json',
                 'Cast_Designs.json', 'References/index.json'):
        (kit / name).parent.mkdir(exist_ok=True)
        shutil.copyfile(HERE / name, kit / name)
    (nodes / 'hitz-local.json').write_text(json.dumps(dict(kit=str(kit), bundle=str(HERE))))
    sys.path.insert(0, str(nodes))
    import overnight as batch
    import numpy as np

    class Tones:
        def generate(self, ref, texts, mode, seed):
            t = np.arange(batch.RATE // 3) / batch.RATE
            return [batch.wav(.2 * np.sin(2 * np.pi * (300 + len(s)) * t)) for s in texts]

        def release(self):
            pass

    def run(name, scope, export=False):
        folder = batch.OUT / 'Jobs' / name
        folder.mkdir(parents=True)
        cfg = dict(cast='box', scope=scope, bs=4, mode='full', gap=210, retries=0,
                   export=export, awake=False)
        job = batch.Job(folder, cfg, Tones())
        with patch.object(batch.w, 'reference', side_effect=lambda engine, role, *args: {'sha': role}):
            job.start_job()
        return job

    assert set(batch.targets('game')) == batch.v.GAME
    assert len(batch.targets('game')) == 6657
    pilot = run('pilot', 'check')
    assert len(pilot.rows) == 24 and not pilot.flags
    subset = ['ANA-00-up', 'ANA-00-goal', 'ANA-00-normal', 'react-1506']
    with patch.object(batch, 'targets', return_value=subset):
        first = run('first', 'game')
        assert first.stats == {'Reused': 3, 'Generated': 1}
    pack = kit / 'GamePacks/box'
    call = pack / 'ANA-00-normal.wav'
    truncated = call.read_bytes()[:-512]
    call.write_bytes(truncated)
    try:
        batch.raw_audio(truncated)
    except ValueError as exc:
        assert 'Truncated' in str(exc)
    else:
        raise AssertionError('Read a partial recording as complete')
    manual = pack / 'ANA-00-name.wav'
    flat = batch.wav(np.full(batch.RATE, .25))
    manual.write_bytes(flat)
    for path in (manual, call):
        try:
            batch.game_audio.encode(path, path.stem)
        except ValueError as exc:
            assert 'Silent' in str(exc) or 'Truncated' in str(exc)
        else:
            raise AssertionError(f'Encoded damaged take {path.name}')
    with patch.object(batch, 'targets', return_value=subset + [manual.stem]):
        resumed = run('resumed', 'game', export=True)
    assert resumed.stats == {'Resumed': 3, 'Generated': 1, 'Protected issue': 1}
    assert (resumed.folder / 'Replaced/box' / call.name).read_bytes() == truncated
    assert manual.read_bytes() == flat
    subprocess.run([sys.executable, '-I', '-S', __file__, '--playback', str(resumed.archive)], check=True)


if __name__ == '__main__':
    with TemporaryDirectory() as tmp:
        if sys.argv[1:2] == ['--playback']:
            check_playback(sys.argv[2], Path(tmp).resolve())
        else:
            check_recording(Path(tmp).resolve())
            print('Sound check reuse, damaged take recovery, manual protection and offline playback passed.')
