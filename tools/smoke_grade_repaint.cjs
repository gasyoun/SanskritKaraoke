// H6333 browser regression for grade overlays, with no microphone or service.
// Run: CHROME_PATH=/path/to/chromium node tools/smoke_grade_repaint.cjs
// Requires Playwright and a local Chromium; with Playwright's Chromium installed,
// CHROME_PATH is optional. All page resources are routed in-process.
'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

const root = process.argv[2] || path.resolve(__dirname, '..');
const origin = 'http://sanskrit-karaoke.test.invalid';
const id = 'h6333-synthetic';
const verse = { id, s1: 'रामो वनं गच्छति', s2: 'सीता पठति पुस्तकम्' };
const grade = {
  rhythm_percent: 91, attempted: 3, total_syllables: 4, weakest3: [],
  per_syllable: {
    s1: [{ index: 0, grade: 94, delta_ms: 18, syl: 'rā' },
         { index: 1, grade: null, delta_ms: null, syl: 'mo' }],
    s2: [{ index: 0, grade: 61, delta_ms: -117, syl: 'sī' },
         { index: 1, grade: 29, delta_ms: 213, syl: 'tā' }],
  },
};
const expected = [
  { rings: ['#2E7D32'], strips: [['94', '—']] },
  { rings: ['#F9A825', '#C62828'], strips: [['61', '29']] },
];
const empty = [{ rings: [], strips: [] }, { rings: [], strips: [] }];

function fixtureRoute(route) {
  const request = route.request();
  const url = new URL(request.url());
  if (url.origin !== origin || request.method() !== 'GET') return route.abort();
  const file = url.pathname;
  if (file === '/verses/data/' + id + '.json') return route.fulfill({ json: verse });
  if (file === '/src/scripts/cloud_sync.js' || file === '/src/scripts/firebase-config.js') {
    return route.fulfill({ contentType: 'application/javascript', body: '' });
  }
  if (file !== '/student.html' && !/^\/src\/(?:[a-z-]+\.css|(?:scripts|core)\/[a-zA-Z0-9_-]+\.js)$/.test(file)) {
    return route.abort();
  }
  const type = file.endsWith('.html') ? 'text/html' :
    file.endsWith('.css') ? 'text/css' : 'application/javascript';
  return route.fulfill({
    body: fs.readFileSync(path.join(root, file.slice(1))),
    contentType: type + '; charset=utf-8',
  });
}

async function readOverlays(page) {
  return page.evaluate(() => ['s1', 's2'].map((key) => {
    const block = document.getElementById('block-' + key);
    return {
      rings: Array.from(block.querySelectorAll('.rg-ring'), (ring) => ring.getAttribute('stroke')),
      strips: Array.from(block.querySelectorAll('.rg-strip'), (strip) =>
        Array.from(strip.querySelectorAll('span'), (span) => span.textContent.trim())),
    };
  }));
}

async function frame(page) {
  await page.evaluate(() => new Promise((resolve) =>
    requestAnimationFrame(() => requestAnimationFrame(resolve))));
}

async function redraw(page, control, full = false) {
  const nodes = await page.locator(full ? '.shloka-block' : '.wave-svg-wrap').elementHandles();
  assert.equal(nodes.length, 2, 'test requires two rendered waves');
  if (full) {
    // The student data loader invokes this same button to rebuild the view.
    await page.locator(control).evaluate((button) => button.click());
  } else {
    await page.locator(control).click({ timeout: 5000 });
  }
  await frame(page);
  for (const node of nodes) assert.equal(await node.evaluate((el) => el.isConnected), false,
    'the control did not detach the previous wave DOM');
}

async function run() {
  const browser = await chromium.launch({
    executablePath: process.env.CHROME_PATH || undefined,
    args: ['--disable-background-networking'],
  });
  try {
    const context = await browser.newContext({ serviceWorkers: 'block', viewport: { width: 1280, height: 900 } });
    await context.route('**/*', fixtureRoute);
    let posts = 0;
    context.on('request', (req) => { if (req.method() !== 'GET') posts++; });
    await context.addInitScript(() => {
      window.__microphoneCalls = 0;
      Object.defineProperty(navigator, 'mediaDevices', {
        value: { getUserMedia() { window.__microphoneCalls++; throw new Error('Recording not allowed'); } },
      });
      const setItem = Storage.prototype.setItem;
      Storage.prototype.setItem = function (key, val) {
        if (key !== 'telemetry') setItem.call(this, key, val);
      };
      navigator.sendBeacon = () => false;
    });
    const page = await context.newPage();
    await page.goto(origin + '/student.html?id=' + id);
    await page.locator('#block-s2 .syl-node[data-col="1"]').first().waitFor({ timeout: 8000 });
    await page.evaluate((result) => {
      SKRecordGrade.render(result);
      // Explicit first paint used on the baseline too; redraw must not need it.
      SKRecordGrade.repaint(result);
    }, grade);
    assert.deepEqual(await readOverlays(page), expected, 'synthetic grade did not initially paint');
    const failures = [];
    async function check(expectedOverlays, label) {
      try { assert.deepEqual(await readOverlays(page), expectedOverlays, label); }
      catch (err) { failures.push(err); }
    }
    await redraw(page, '#dev-toggle-s1');
    await check(expected, 'Devanagari toggle lost or duplicated the grade overlays');
    await redraw(page, '#dev-toggle-s2');
    await check(expected, 'IAST toggle lost or duplicated the grade overlays');
    await redraw(page, '#btn-go', true);
    await check(expected, 'full student render lost or duplicated the grade overlays');
    assert.match(await page.locator('#rg-result').innerText(), /91%/, 'score card did not survive redraw');

    await page.evaluate(() => history.replaceState(null, '', '?id=other-synthetic'));
    await redraw(page, '#dev-toggle-s1');
    await check(empty, 'a different verse inherited the previous grade overlays');
    if (await page.locator('#rg-result').isVisible()) {
      failures.push(new Error('a different verse kept the previous score card'));
    }

    await page.evaluate((result) => {
      SKRecordGrade.render(result);
      SKRecordGrade.repaint(result);
      SKRecordGrade.clear();
    }, grade);
    await redraw(page, '#dev-toggle-s2');
    await check(empty, 'an explicitly cleared grade returned after redraw');
    assert.equal(await page.evaluate(() => window.__microphoneCalls), 0);
    assert.equal(posts, 0, 'smoke must not post data');
    if (failures.length) {
      for (const e of failures) console.error(e.message);
      throw new Error(String(failures.length) + ' grade redraw invariants failed');
    }
    console.log('PASS: student-page script toggles, full render, verse change, clear, no recording or POST');
  } finally {
    await browser.close();
  }
}

run().catch((err) => { console.error(err.stack); process.exitCode = 1; });
