// Browser authoring boundary only. This is a readiness check, not an accuracy estimate.
const rows = ['s1', 's2'];
const modes = new Set(['auto', 'linear', 'tapped', 'unknown']);
const labels = (data, key) => Array.from(data?.[key] ?? [], item => item?.syl);
const copy = (object, key) => Array.isArray(object?.[key]) ? [...object[key]] : [];
const same = (a, b) => Array.isArray(a) && a.length === b.length && b.every((v, i) => v === a[i]);
const empty = () => ({s1: [], s2: []});

export function timingRecord(mode, data, times, confidence, reviewed = false) {
  const rec = { version: 1, mode: modes.has(mode) ? mode : 'unknown', reviewed: reviewed === true,
    labels: {}, times: {}, confidence: {} };
  for (const k of rows) {
    rec.labels[k] = labels(data, k);
    rec.times[k] = copy(times, k);
    rec.confidence[k] = copy(confidence, k);
  }
  return rec;
}

export function snapshotMatches(rec, data, times) {
  return rec?.version === 1 && modes.has(rec.mode) && rows.every(k =>
    Array.isArray(times?.[k]) && same(rec.labels?.[k], labels(data, k)) &&
    same(rec.times?.[k], Array.from(times[k])));
}

export function timingShape(data, times, duration) {
  let prev = -1, total = 0;
  for (const k of rows) {
    const lab = labels(data, k), t = times?.[k];
    if (!Array.isArray(t) || t.length !== lab.length) return 'length';
    for (let i = 0; i < lab.length; i++) {
      const v = t[i];
      if (typeof lab[i] !== 'string' || !lab[i].trim()) return 'labels';
      if (!Number.isFinite(v) || v < 0 || (Number.isFinite(duration) && duration > 0 && v >= duration)) return 'bounds';
      if (v <= prev) return 'order';
      prev = v; total++;
    }
  }
  return total ? '' : 'empty';
}

export function timingStatus(data, times, rec, duration) {
  const shape = timingShape(data, times, duration);
  if (shape) return shape;
  if (!snapshotMatches(rec, data, times)) return 'unchecked';
  if (rec.reviewed === true || rec.mode === 'tapped') return 'ready';
  if (rec.mode !== 'auto') return 'unchecked';
  // Same threshold as the editor's orange marks; a score is not an error in milliseconds.
  return rows.every(k => {
    const c = rec.confidence?.[k], n = times[k].length;
    return Array.isArray(c) && c.length === n && Array.from(c).every(v =>
      Number.isFinite(v) && v >= 0.5 && v <= 1);
  }) ? 'ready' : 'confidence';
}

export function usableScores(rec) {
  const out = empty();
  for (const k of rows) {
    const c = rec?.confidence?.[k];
    if (Array.isArray(c) && c.length === rec?.times?.[k]?.length &&
        Array.from(c).every(v => Number.isFinite(v) && v >= 0 && v <= 1)) out[k] = [...c];
  }
  return out;
}

export function reviewedRecord(data, times, rec) {
  const mode = rec?.version === 1 && modes.has(rec.mode) ? rec.mode : 'unknown';
  // A moved marker no longer owns the estimator's score.
  const c = snapshotMatches(rec, data, times) ? usableScores(rec) : empty();
  return timingRecord(mode, data, times, c, true);
}

export function exportTimingMeta(rec) {
  const meta = {generator: rec.reviewed ? 'browser-reviewed-' + rec.mode :
    rec.mode === 'tapped' ? 'manual' : 'browser-v1'};
  if (rec.mode !== 'unknown') meta.auto_generated = rec.mode === 'auto' || rec.mode === 'linear';
  return meta;
}
