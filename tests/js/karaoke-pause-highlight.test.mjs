import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';
import vm from 'node:vm';

const app = await readFile(new URL('../../src/scripts/app.js', import.meta.url), 'utf8');
const core = await readFile(new URL('../../src/core/karaoke-frame.js', import.meta.url), 'utf8');
const { currentSylIndex } = await import(
  `data:text/javascript;base64,${Buffer.from(core).toString('base64')}`
);

// Use the actual two browser loops and their shared selector. The fixture
// substitutes just the clock, paint hooks and scheduling (one frame per call).
function body(name) {
  const match = app.match(new RegExp(`^function ${name}\\([^\\n]*\\) \\{[\\s\\S]*?^\\}`, 'm'));
  assert.ok(match, name);
  return match[0];
}
const routines = ['_currentSylIndex', '_karaokeLoop', '_mainHighlightLoop'].map(body).join('\n');
const markedBounds = [[.1, .9], [1.3, 1.8], [2.1, 2.8], [3.2, 3.8]];

function simulate(bounds) {
  const preview = { paused: false, ended: false, currentTime: 0 };
  const active = { s1: null, s2: null };
  const context = vm.createContext({
    _coreCurrentSylIndex: currentSylIndex,
    _padaBounds: bounds,
    TAP: { times: {s1: [.1, .24, 1.4], s2: [2.1, 2.25, 3.3]} },
    DATA: {s1: [{type: 'laghu'}, {type: 'guru'}, {type: 'laghu'}],
           s2: [{type: 'laghu'}, {type: 'guru'}, {type: 'laghu'}]},
    document: { getElementById: () => preview },
    _clearKaraokeHighlightKey: key => { active[key] = -1; },
    _updateKaraokeHighlightKey: (key, t) => { active[key] = context._currentSylIndex(key, t); },
    requestAnimationFrame: () => 1,
    refreshWaveform: () => {},
  });
  vm.runInContext(routines, context);
  return (loop, key, time) => {
    preview.currentTime = time;
    context[loop]();
    return active[key];
  };
}

const loops = ['_karaokeLoop', '_mainHighlightLoop'];
test('long syllables remain active, but timed pauses clear each row until the next onset', () => {
  for (const loop of loops) {
    const at = simulate(markedBounds);
    assert.deepEqual([.7, .9, 1.1, 1.35, 1.4].map(t => at(loop, 's1', t)),
                     [1, 1, -1, -1, 2], loop);
    assert.deepEqual([2.6, 2.8, 3, 3.25, 3.3].map(t => at(loop, 's2', t)),
                     [1, 1, -1, -1, 2], loop);
  }
});

test('spacing between onsets alone never declares silence', () => {
  for (const loop of loops) {
    const unmarked = simulate(null);
    assert.equal(unmarked(loop, 's1', 1.1), 1);
    const contiguous = simulate([[.1, 1.3], [1.3, 1.8], ...markedBounds.slice(2)]);
    assert.equal(contiguous(loop, 's1', 1.35), 1);
  }
});
