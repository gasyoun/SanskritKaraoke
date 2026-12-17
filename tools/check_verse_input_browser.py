"""Offline browser acceptance for the actual authoring form, module and rendering.
From the repository root: python tools/check_verse_input_browser.py
Dependencies: Playwright and Chromium (or set KARAOKE_CHROMIUM to its binary).
All requests are intercepted; no service, audio, login, or deployed site is touched.
"""
import json
import mimetypes
import os
from pathlib import Path
import shutil
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'https://verse-input.test'
ALLOWED = {'index.html', 'src/style.css', 'src/scripts/app.js', 'src/scripts/strings.js'}
ALLOWED.update('src/core/' + f.name for f in (ROOT / 'src/core').iterdir() if f.suffix in {'.js', '.mjs'})


def serve(route):
    url = urlsplit(route.request.url)
    path = url.path.lstrip('/') or 'index.html'
    if url.scheme == 'https' and url.netloc == 'verse-input.test' and path in ALLOWED:
        route.fulfill(body=(ROOT / path).read_bytes(), content_type=mimetypes.guess_type(path)[0] or 'text/plain')
    else:
        route.abort()


def main():
    v = json.loads((ROOT / 'verses/data/subh_2745.json').read_text(encoding='utf-8'))
    a, b = v['s1'], v['s2']
    with sync_playwright() as p:
        binary = os.getenv('KARAOKE_CHROMIUM') or shutil.which('chromium') or shutil.which('google-chrome')
        browser = p.chromium.launch(headless=True, executable_path=binary)
        ctx = browser.new_context(service_workers='block', accept_downloads=False)
        ctx.route('**/*', serve)
        page = ctx.new_page()
        page.goto(ORIGIN, wait_until='load')
        page.wait_for_function("typeof window.runPipeline === 'function'")
        checked = []

        def enter(raw, scheme='DEV'):
            page.locator('#dev-input').fill(raw)
            page.locator('#scheme-select').select_option(scheme)
            page.locator('#btn-go').click()
            # Triggering the button is synchronous; wait for fonts + rendering too.
            page.evaluate("async () => {await document.fonts.ready; await new Promise(requestAnimationFrame)}")

        def hidden():
            return [page.locator('#' + name).input_value() for name in ('s1dev', 's2dev')]

        def labels():
            return [page.locator('.syl-node[data-key="' + k + '"] text').all_text_contents() for k in ('s1', 's2')]

        def success():
            assert page.locator('#msg').evaluate("el => el.classList.contains('ok')"), page.locator('#msg').inner_text()

        enter(a + '\n' + b)
        success()
        canonical = labels()
        assert hidden() == [a, b] and [len(s) for s in canonical] == [16, 16] and canonical[0] != canonical[1]
        checked.append('canonical two lines / 16+16')
        enter(a + ' ' + b)
        success()
        assert labels() == canonical
        checked.append('single line / same 32 ordered rendered labels')
        enter('rāmaḥ\nasti\nsītā\nvadati', 'IAST')
        success()
        four = [['rā', 'maḥ', 'as', 'ti'], ['sī', 'tā', 'va', 'da', 'ti']]
        assert labels() == four, labels()
        checked.append('IAST four padas / all 9 rendered labels')
        enter('rāmaḥ asti | sītā vadati ||12||', 'IAST')
        success()
        assert labels() == four and '१२' in hidden()[1]
        checked.append('ASCII bars / final numbered danda')
        enter('ra\u0304mah\u0323 asti\nsi\u0304ta\u0304 vadati', 'IAST')
        success()
        assert labels() == four
        checked.append('NFD and NFC equivalent')
        for title, raw in [('separate invocation', 'ॐ\n' + a + '\n' + b),
                           ('A/A/B with equal counts', '\n'.join([a, a, b])),
                           ('unmarked single line', 'रामः अस्ति')]:
            previous = (hidden(), labels())
            enter(raw)
            assert page.locator('#msg').evaluate("el => el.classList.contains('err')"), title
            assert (hidden(), labels()) == previous, title
            checked.append(title + ' / previous render and fields unchanged')
        print('Chromium ' + browser.version + ' / ' + str(len(checked)) + ' cases')
        print('\n'.join(checked))
        ctx.close()
        browser.close()


if __name__ == '__main__':
    main()
