#!/usr/bin/env python3
"""
Gold-standard alignment harness (ADR-0003).

Compares CLI-generated timings against hand-timed reference verses.
Acceptance criterion: ≥90% of syllables within ±50 ms.

Usage:
    python tools/eval_alignment.py --audio <audio_dir> --manifest <approved_gold_ids.json>
    python tools/eval_alignment.py --audio <audio_dir> --subset [--verses verses/data] [--tol 0.050]

Reference verses: verse JSONs with timing.auto_generated == False (produced by
extract_timing_from_session.py). Full acceptance fails before scoring when an
expected reference or recording is missing; only explicit subset mode skips these.

Full acceptance requires --manifest PATH: a JSON object with a non-empty
verse_ids list from the approved gold inventory (not derived from files found).
Use --subset for diagnostics; its exit 0 is explicitly not full acceptance.
"""
import sys, os, json, argparse, math, hashlib, re

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT  = os.path.dirname(TOOLS_DIR)

# Import the alignment library from the same package
sys.path.insert(0, TOOLS_DIR)
from align_chapter import (
    align_verse, syllabify_verse, _load_params, AUDIO_EXTS
)

# ── Helpers ───────────────────────────────────────────────────────────────────
def unique_object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError(f"duplicate JSON key: {key!r}")
        value[key] = item
    return value


def invalid_json_constant(value):
    raise ValueError(f"invalid JSON number: {value}")


def load_references(verses_dir, invalid_json):
    """
    Return a list of verse dicts that have hand-timed timing (auto_generated != True).
    """
    refs = []
    for fname in sorted(os.listdir(verses_dir)):
        if not fname.endswith('.json'):
            continue
        vpath = os.path.join(verses_dir, fname)
        try:
            with open(vpath, encoding='utf-8') as f:
                v = json.load(f, object_pairs_hook=unique_object, parse_constant=invalid_json_constant)
        except (OSError, ValueError):
            invalid_json.add(os.path.splitext(fname)[0])
            continue
        if not isinstance(v, dict) or not valid_verse_id(v.get('id')):
            continue
        timing = v.get('timing')
        if not isinstance(timing, dict):
            continue
        if timing.get('auto_generated', False) is not False:
            continue
        if not timing.get('s1') and not timing.get('s2'):
            continue
        refs.append(v)
    return refs

def valid_verse_id(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", value) is not None


def read_manifest(path):
    with open(path, "rb") as f:
        data = f.read()
    payload = json.loads(data, object_pairs_hook=unique_object, parse_constant=invalid_json_constant)
    # Do not accept alternate/unknown authority fields. The release coordinates
    # and approved source witnesses belong in the external immutable receipt.
    if not isinstance(payload, dict) or set(payload) != {"verse_ids"}:
        raise ValueError("manifest schema: expected only the verse_ids field")
    ids = payload["verse_ids"]
    if not isinstance(ids, list) or not ids or any(not valid_verse_id(vid) for vid in ids):
        raise ValueError("expected a non-empty verse_ids array of valid IDs")
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate expected verse ID")
    return ids, hashlib.sha256(data).hexdigest()


def find_audio(verse_id, audio_dir):
    for ext in AUDIO_EXTS:
        p = os.path.join(audio_dir, verse_id + ext)
        if os.path.isfile(p):
            return p
    return None

def compare_timings(ref_times, gen_times, tol):
    """
    Compare reference and generated timing arrays.
    Returns (n_within_tol, n_total, per_syllable list of abs errors).
    """
    for times in (ref_times, gen_times):
        if not isinstance(times, (list, tuple)) or any(
            type(t) not in (int, float) or not math.isfinite(t) or t < 0 for t in times
        ):
            raise ValueError("onsets must be finite, nonnegative numbers")
        if any(later <= earlier for earlier, later in zip(times, times[1:])):
            raise ValueError("timings must be strictly increasing")
    if len(ref_times) != len(gen_times):
        raise ValueError(f"timing count differs: expected {len(ref_times)}, generated {len(gen_times)}")
    errors = [abs(ref - gen) for ref, gen in zip(ref_times, gen_times)]
    return sum(e <= tol for e in errors), len(ref_times), errors

# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description='Alignment gold-standard harness (ADR-0003)')
    parser.add_argument('--audio', required=True,
                        help='Directory containing audio files (m4a / mp3 / wav …)')
    parser.add_argument('--verses', default=os.path.join(REPO_ROOT, 'verses', 'data'),
                        help='Verse data directory (default: verses/data)')
    parser.add_argument('--tol', type=float, default=0.050,
                        help='Tolerance in seconds (default 0.050 = ±50 ms)')
    parser.add_argument('--accept', type=float, default=0.90,
                        help='Acceptance threshold 0–1 (default 0.90 = 90%%)')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--manifest', metavar='PATH',
                      help='Full acceptance: approved JSON with one unique key, {"verse_ids": [...]}')
    mode.add_argument('--subset', action='store_true',
                      help='Score available overlap only; exit 0 is diagnostic, not full acceptance')
    parser.add_argument('--verbose', '-v', action='store_true')
    args = parser.parse_args()

    verses_dir = args.verses
    audio_dir  = args.audio
    tol        = args.tol
    accept     = args.accept

    if not math.isfinite(tol) or tol < 0 or not math.isfinite(accept) or not 0 <= accept <= 1:
        parser.error("--tol must be finite and nonnegative; --accept must be finite within [0, 1]")

    if not os.path.isdir(verses_dir):
        print(f'ERROR: verses dir not found: {verses_dir}', file=sys.stderr)
        sys.exit(1)
    if not os.path.isdir(audio_dir):
        print(f'ERROR: audio dir not found: {audio_dir}', file=sys.stderr)
        sys.exit(1)

    invalid_json = set()
    refs = load_references(verses_dir, invalid_json)
    indexed = {}
    duplicate_ids = set()
    for verse in refs:
        vid = verse["id"]
        if vid in indexed:
            duplicate_ids.add(vid)
        indexed[vid] = verse
    if args.manifest:
        try:
            expected_ids, digest = read_manifest(args.manifest)
        except (OSError, ValueError) as e:
            print(f'NOT ACCEPTED (manifest invalid: {e})')
            sys.exit(1)
        print(f'Evaluation scope: FULL MANIFEST sha256={digest}')
    else:
        expected_ids = sorted(indexed)
        print('Evaluation scope: SUBSET (diagnostic only; cannot establish full acceptance)')
    if args.manifest:
        ambiguous_inputs = sorted(invalid_json.intersection(expected_ids))
        if ambiguous_inputs:
            print('NOT ACCEPTED (invalid or ambiguous JSON for expected references: ' + ', '.join(ambiguous_inputs) + ')')
            sys.exit(1)
    collisions = sorted(duplicate_ids.intersection(expected_ids))
    if collisions:
        print('NOT ACCEPTED (duplicate reference IDs: ' + ', '.join(collisions) + ')')
        sys.exit(1)

    missing_refs = [vid for vid in expected_ids if vid not in indexed]
    usable = []
    missing_audio = []
    for vid in expected_ids:
        if vid not in indexed:
            continue
        audio = find_audio(vid, audio_dir)
        if audio:
            usable.append((indexed[vid], audio))
        else:
            missing_audio.append(vid)
    print(f'Audio coverage: {len(usable)}/{len(expected_ids)} expected reference verses.')
    if missing_refs:
        print('Missing or unusable references: ' + ', '.join(missing_refs))
    if missing_audio:
        print('Missing audio: ' + ', '.join(missing_audio))
    if args.manifest and (missing_refs or missing_audio):
        print('NOT ACCEPTED (incomplete full manifest; no score computed)')
        sys.exit(1)
    if not usable:
        print('NOT ACCEPTED (no reference has matching audio)')
        sys.exit(1)
    params = _load_params()

    print(f'Evaluating {len(usable)} verse(s)  tol=±{tol*1000:.0f}ms  accept={accept*100:.0f}%')
    print('─' * 72)

    total_within = 0
    total_syls   = 0
    all_results  = []
    structural_failures = 0

    for verse, audio_path in usable:
        vid = verse['id']
        ref_timing = verse['timing']
        print(f'{vid} … ', end='', flush=True)

        expected = 0
        try:
            for key in ('s1', 's2'):
                field = ref_timing.get(key, [])
                if not isinstance(field, list):
                    raise ValueError(f"reference {key} must be an onset array")
                expected += len(field)
                compare_timings(field, field, tol)
            if not expected:
                raise ValueError("reference has no onsets")

            result = align_verse(audio_path, verse, verses_dir, params=params, verbose=args.verbose)
            gen = result['timing']
            verse_within = 0
            verse_total = 0
            key_results = {}
            for key in ('s1', 's2'):
                ref_t = ref_timing.get(key, [])
                gen_t = gen.get(key, [])
                n_within, n_total, errors = compare_timings(ref_t, gen_t, tol)
                verse_within += n_within
                verse_total += n_total
                key_results[key] = {
                    'n_within': n_within, 'n_total': n_total,
                    'mean_err_ms': (sum(errors) / len(errors) * 1000) if errors else 0,
                    'max_err_ms': (max(errors) * 1000) if errors else 0,
                    'errors': errors,
                }
        except Exception as e:
            structural_failures += 1
            total_syls += expected
            all_results.append({'id': vid, 'pass': False, 'pct': 0, 'n': expected})
            print(f'FAIL  0/{expected} (alignment or structure invalid: {e})')
            continue

        pct = verse_within / verse_total
        pass_fail = 'PASS' if pct >= accept else 'FAIL'
        mean_err  = sum(
            key_results[k]['mean_err_ms'] for k in key_results
        ) / max(len(key_results), 1)

        print(
            f'{pass_fail}  {verse_within}/{verse_total} ({pct*100:.1f}%)  '
            f'mean={mean_err:.1f}ms'
        )

        if args.verbose:
            for key, kr in key_results.items():
                print(
                    f'    {key}: {kr["n_within"]}/{kr["n_total"]}  '
                    f'mean={kr["mean_err_ms"]:.1f}ms  max={kr["max_err_ms"]:.1f}ms'
                )
            for key, kr in key_results.items():
                bad = [(i, e*1000) for i, e in enumerate(kr['errors']) if e > tol]
                if bad:
                    print(f'    {key} outliers: ' + ', '.join(f'syl{i}={e:.1f}ms' for i, e in bad))

        total_within += verse_within
        total_syls   += verse_total
        all_results.append({'id': vid, 'pass': pct >= accept, 'pct': pct, 'n': verse_total})

    print('─' * 72)
    if total_syls == 0:
        print('No syllables evaluated.')
        sys.exit(1)

    overall_pct = total_within / total_syls
    overall_pass = overall_pct >= accept and structural_failures == 0
    n_pass = sum(1 for r in all_results if r['pass'])
    n_fail = len(all_results) - n_pass

    print(
        f'Overall: {total_within}/{total_syls} ({overall_pct*100:.1f}%) within ±{tol*1000:.0f}ms'
    )
    print(f'Verses:  {n_pass} PASS  {n_fail} FAIL')
    print()
    if structural_failures:
        print(f'✗ NOT ACCEPTED ({structural_failures} invalid or failed verse(s))')
    elif overall_pass and args.subset:
        print(f'✓ SUBSET THRESHOLD MET ({overall_pct*100:.1f}% >= {accept*100:.0f}%); not full acceptance')
    elif overall_pass:
        print(f'✓ ACCEPTED  ({overall_pct*100:.1f}% >= {accept*100:.0f}%)')
    else:
        print(f'✗ NOT ACCEPTED  ({overall_pct*100:.1f}% < {accept*100:.0f}%)')
        print('  Tune alignment_params.json constants and re-run.')

    sys.exit(0 if overall_pass else 1)

if __name__ == '__main__':
    main()
