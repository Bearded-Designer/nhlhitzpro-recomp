"""Run against the self-contained artifacts, with no external network requests."""
import json
import os
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def test_browser():
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.getenv("CHROMIUM") or shutil.which("chromium"),
                                    args=["--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
        page = browser.new_page(viewport={"width": 1024, "height": 640})
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
        page.set_default_timeout(45000)

        def serve(route):
            name = route.request.url.split('?')[0].rsplit('/', 1)[-1]
            if name in ('CameraFit.html', 'Anaheim.html'):
                route.fulfill(path=ROOT / name, content_type='text/html')
            elif name == 'favicon.ico':
                route.fulfill(status=204)
            else:
                errors.append('External request ' + route.request.url)
                route.abort()

        def contents(selector):
            with page.expect_download() as download:
                page.click(selector)
            return download.value.path().read_bytes()

        def load(selector, body):
            page.set_input_files(selector, {'name': 'input.json', 'mimeType': 'application/json', 'buffer': body})

        page.route("**/*", serve)
        page.goto('http://localhost/CameraFit.html')
        camera = contents('#save')
        assert json.loads(camera)['schema'] == 'anaheim.camera.v1'
        page.goto('http://localhost/Anaheim.html?verify&pause=1')
        page.wait_for_selector('[data-ready]')
        for name in ['live', 'pressure', 'power', 'home', 'away', 'break', 'intro']:
            page.click('[data-cue=' + name + ']')
            page.wait_for_selector('[data-cue=' + name + '][aria-pressed=true]')
        page.select_option('#camera','photo')
        page.wait_for_function("Math.abs(view.clientWidth/view.clientHeight-.75) < 0.02")
        for view in ['corner', 'broadcast', 'center', 'ice', 'end']:
            page.select_option('#camera', view)
        png = contents('#shot')
        assert png.startswith(b'\x89PNG') and len(png) > 50000
        page.click('#lighting')
        page.click('#edit summary')
        page.select_option('#editCue', 'home')
        page.locator('#edit-duration').fill("9.4")
        page.locator('#washColor').fill('#2837ea')
        settings = contents('#saveLights')
        home = json.loads(settings)['cues']['home']
        assert home['color'] == '#2837ea' and home['duration'] == 9.4
        page.click('#defaults')
        load('#readLights', settings)
        page.wait_for_function("document.querySelector('#message').textContent.includes('Loaded all')")
        assert page.locator('#edit-duration').input_value() == '9.4'
        load('#readCamera', camera)
        page.wait_for_function("document.querySelector('#camera').value==='matched'")
        page.click('#close')
        page.set_viewport_size({'width': 390, 'height': 844})
        page.wait_for_function("Math.abs(view.clientWidth/view.clientHeight-"+str(json.loads(camera)['aspect'])+") < 0.02")
        page.select_option('#camera', 'end')
        page.click('#demo')
        page.wait_for_selector('[data-cue=intro][aria-pressed=true]')
        page.click('#pause')
        page.wait_for_selector('[aria-label="Resume animation"]')
        page.click('#lighting')
        page.click('#defaults')
        page.click('#close')
        for sec,clock,score,advantage in [(13,'5:08','1   –   3','TOR PP  2:00'),
                                          (20,'4:48','2   –   3','TOR PP  1:40'),
                                          (27,'3:53','2   –   3','TOR PP  0:45'),
                                          (32,'3:49','2   –   4','Even strength'),
                                          (20,'4:48','2   –   3','TOR PP  1:40')]:
            page.locator('#seek').fill(str(round(sec/44.5,4)))
            page.wait_for_function("t=>situation.textContent.includes(t)",arg=clock)
            assert score in page.locator('#situation').text_content()
            assert page.locator('#advantage').text_content()==advantage
        page.click('#demo')
        assert page.locator('#seek').is_hidden()
        page.wait_for_selector('#match', state='hidden')
        page.wait_for_selector('[data-cue=live][aria-pressed=true]')
        page.click('#pause')
        for width,height in [(320,600),(390,844),(667,375),(768,1024),(1440,900)]:
            page.set_viewport_size({'width':width, 'height':height})
            fits=page.evaluate("""() => Array.from(document.querySelectorAll('header button,.cue,.playback button,#camset'))
              .filter(el=>el.offsetWidth).every(el=>{
                let r=el.getBoundingClientRect();
                return r.left>=-1&&r.right<=innerWidth+1&&r.top>=-1&&r.bottom<=innerHeight+1;
              })""")
            assert fits, (width,height)
        assert not errors, errors
        browser.close()
    print('Browser checks passed for offline rendering, controls, exports, camera fit and five viewport sizes.')


if __name__ == '__main__':
    test_browser()
