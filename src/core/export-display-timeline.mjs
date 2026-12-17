/** Browser-export display policy only; not onset or acoustic-duration estimation. */

const MAX_VISUAL_HOLD = 0.3;
const halves = ['s1', 's2'];

/**
 * Return exclusive, rendering-only endpoints for halves with no explicit end.
 * An explicit end is not inferred over, even if supplied in only one half.
 * null means a malformed or out-of-decoded-audio tap timeline; this helper
 * cannot confirm a review or authorize an export.
 */
export function exportFallbackDisplayEnds(timing, padaBounds, duration, fps) {
  if (!Number.isFinite(duration) || duration <= 0 || !Number.isFinite(fps) || fps < 1) return null;
  let previous = -1;
  for (const key of halves) {
    const times = timing?.[key];
    if (!Array.isArray(times)) return null;
    for (const onset of times) {
      if (!Number.isFinite(onset) || onset < 0 || onset >= duration || onset <= previous) return null;
      previous = onset;
    }
  }
  if (previous === -1) return null;

  const ends = {};
  for (const [i, key] of halves.entries()) {
    const times = timing[key];
    // null/undefined means absent. Keep any supplied endpoint on the old path.
    if (!times.length || padaBounds?.[2 * i + 1]?.[1] != null) continue;
    const last = times.at(-1);
    const gap = times.length > 1 ? last - times.at(-2) : MAX_VISUAL_HOLD;
    // One frame when there is room; moving the mark or drawing over the next
    // half would be wrong when the next mark/end is closer than one frame.
    const durationOfHold = Math.max(1 / fps, Math.min(MAX_VISUAL_HOLD, gap));
    const next = i === 0 ? (timing.s2[0] ?? duration) : duration;
    ends[key] = Math.min(last + durationOfHold, next, duration);
  }
  return ends;
}
