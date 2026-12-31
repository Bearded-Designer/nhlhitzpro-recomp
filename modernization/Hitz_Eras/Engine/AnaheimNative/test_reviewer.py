"""Exercise the local F9 reviewer with invented CSVs and generated BMP swatches."""
import json
import os
from pathlib import Path
import shutil
import struct

from playwright.sync_api import expect, sync_playwright

HERE = Path(__file__).resolve().parent
HEADER = ('frame,attempts,draw,width,height,triangles,gpu,combiner,depth,blend,'
          'left,top,right,bottom,base_id,stage0,stage1,stage2,stage3,'
          'ribbon_id,ribbon_id_2,screen_id,ice_id')
ROLES = ['ribbon1', 'ribbon2', 'screen', 'ice']
IDS = [f'A1100000000000{i:02X}' for i in range(8)]
SCHEMA = 'anaheim.surfaces.v1'


def csv_report(frame, version=4):
    # Render target sizes deliberately differ from the texture sizes.
    rows = [','.join(HEADER.split(',')[:19 + version])]
    surfaces = IDS[:7] + [IDS[7] if frame == 10 else '']
    for i, ident in enumerate(surfaces):
        row = [frame, 8, i, 640, 480, 2, 0, 0, 1, 0, '4.0', '8.0', '52.0', '19.0',
               ident, '', '', '', ''] + [ident if i == j else '' for j in range(version)]
        rows.append(','.join(map(str, row)))
    return {'name': f'anaheim_draws_122_{frame}.csv', 'mimeType': 'text/csv',
            'buffer': '\r\n'.join(rows).encode()}


def bmp(i, w, h):
    pixels = bytes((48, 96, 248, 255)) * w * h
    header = struct.pack('<2sIII', b'BM', 54 + len(pixels), 0, 54)
    header += struct.pack('<IiiHH6I', 40, w, -h, 1, 32, 0, len(pixels), 0, 0, 0, 0)
    return {'name': f'{IDS[i].lower()}_{w}x{h}_f00_fl0.bmp',
            'mimeType': 'image/bmp', 'buffer': header + pixels}


def test_reviewer():
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.getenv('CHROMIUM') or shutil.which('chromium'))
        page = browser.new_page(viewport={'width': 1220, 'height': 900})
        page.set_default_timeout(6500)
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('request', lambda r: errors.append(r.url) if r.url.startswith(('http:', 'https:')) else None)
        page.set_content((HERE / 'Review-Draws.html').read_text(encoding='utf-8'))

        def load_map(value):
            contents = json.dumps(value).encode() if isinstance(value, dict) else value
            page.set_input_files('#readMap', {'name': 'map.json', 'mimeType': 'application/json',
                                               'buffer': contents})

        def inspect(i):
            page.click(f'#results button[data-id="{IDS[i]}"]')
            expect(page.locator('#id')).to_have_text(IDS[i])

        def confirm(i):
            inspect(i)
            expect(page.locator('#match')).to_be_visible()
            expect(page.locator('#role')).to_have_value('')
            page.select_option('#role', ROLES[i])
            expect(page.locator('#add')).to_be_disabled()
            page.check('#verified')
            page.click('#add')
            expect(page.locator(f'[data-role="{ROLES[i]}"] .ok')).to_have_text('Verified')

        def save(keys):
            with page.expect_download() as download:
                page.click('#save')
            assert download.value.suggested_filename == 'Anaheim-surfaces.json'
            path = download.value.path()
            ids = {ROLES[k]: IDS[k] for k in keys}
            assert json.loads(path.read_bytes()) == {'schema': SCHEMA, **ids}
            # Check the launcher accepts the exact bytes produced by the page.
            from launch import read_surfaces
            assert read_surfaces(path) == ids
            return path.read_bytes()

        page.click('#sample')
        expect(page.locator('#results button')).to_have_count(4)
        expect(page.locator('#save')).to_be_disabled()
        expect(page.locator('#role')).to_be_disabled()
        for value, why in [({'screen': 'A103B0315D73AC91'}, 'reserved'),
                           ({'ice': '0'*16}, 'reserved'), ({'ribbon1': 'f'*16}, 'reserved'),
                           ({'other': IDS[0]}, 'Unknown'), ({'screen': 123}, 'invalid'),
                           ({'screen': IDS[0], 'ice': IDS[0].lower()}, 'once')]:
            load_map({'schema': SCHEMA, **value})
            expect(page.locator('#mapNote')).to_contain_text(why)
            expect(page.locator('#save')).to_be_disabled()
        load_map(b'{"schema":"anaheim.surfaces.v1","ice":"1234567890abcdef","ice":"abcd1234567890ef"}')
        expect(page.locator('#mapNote')).to_contain_text('repeated keys')
        for version in (1, 2, 4):
            page.set_input_files('#report', csv_report(10, version))
            expect(page.locator('#summary')).to_contain_text('Frame 10')
            expect(page.locator('#id')).to_be_empty()
        page.set_input_files('#compare', csv_report(10))
        expect(page.locator('#summary')).to_contain_text('identical')
        page.set_input_files('#compare', csv_report(22))
        expect(page.locator('#summary')).to_contain_text('7 shared IDs')
        expect(page.locator('#results button')).to_have_count(8)
        inspect(2)
        expect(page.locator('#ribbon')).to_contain_text('Center screen selected for 1 of 1')
        expect(page.locator('#role')).to_be_disabled()
        sizes = [(64, 8), (1024, 256), (192, 64), (64, 192), (63, 63), (193, 64), (64, 193), (64, 8)]
        page.set_input_files('#images', [bmp(i, *size) for i, size in enumerate(sizes)])
        expect(page.locator('#captureInfo')).to_contain_text('8 capture IDs')
        inspect(7)
        expect(page.locator('#tip')).to_contain_text('must appear in both')
        page.select_option('#filter', 'art')
        expect(page.locator('#results button')).to_have_count(7)
        for i in (4, 5, 6):
            inspect(i)
            expect(page.locator('#tip')).to_contain_text('outside the supported')
            expect(page.locator('#role')).to_be_disabled()
        inspect(1)
        expect(page.locator('#role option[value=screen]')).to_be_disabled()
        confirm(0)
        save([0])
        confirm(1)
        inspect(2)
        expect(page.locator('#role option[value=ribbon1]')).to_be_disabled()
        confirm(2)
        confirm(3)
        expect(page.locator('#ribbon')).to_contain_text('Full-sheet ice selected for 1 of 1')
        data = save(range(4))
        load_map(data)
        expect(page.locator('#mapNote')).to_contain_text('Map loaded')
        expect(page.locator('#save')).to_be_disabled()
        for i in range(4):
            confirm(i)
        save(range(4))
        page.click('[aria-label="Remove Ribbon 1"]')
        save([1, 2, 3])
        page.set_viewport_size({'width': 360, 'height': 820})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.set_input_files('#images', dict(bmp(3, 64, 192), buffer=b'bad bmp'))
        expect(page.locator('#captureInfo')).to_contain_text('1 error in this batch')
        expect(page.locator('#save')).to_be_disabled()
        page.set_input_files('#report', dict(csv_report(10), buffer=b'wrong'))
        expect(page.locator('#workspace')).to_be_hidden()
        expect(page.locator('#save')).to_be_disabled()
        browser.close()
    assert not errors, errors


if __name__ == '__main__':
    test_reviewer()
    print('Anaheim draw comparison and surface map checks passed.')
