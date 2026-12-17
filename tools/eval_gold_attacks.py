#!/usr/bin/env python3
"""Compare Sanskrit syllable starts with the frozen H5227/H5235 attack labels.

Default: enforce only the numerical D5 gold bounds and input integrity.
Exit 0 = gold bounds met on supplied inputs, 1 = bounds failed, 2 = incomplete
or invalid evidence. This cannot certify held-out provenance, the non-gold
movement guard, or approval without manual listening. --report-only makes
the exit code diagnostic. --timing DIR reads sidecars instead of commits.
"""
import argparse
import json
import math
import statistics
import sys
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent.parent
GOLD_PATH = ROOT / "tests" / "fixtures" / "h5227_gold_attacks.json"
D5_MEAN_MS = 100
D5_MAX_MS = 250
# Only avoids float subtraction errors at an exact threshold, not 1 ms rounding.
FLOAT_EPS_MS = 1e-7


def read_json(path):
    with Path(path).open(encoding="utf-8") as f:
        return json.load(f)


def load_gold(path=GOLD_PATH):
    return read_json(path)["verses"]


def _valid_time(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return value >= 0 and math.isfinite(value)
    except OverflowError:
        return False


def _within(ms, limit):
    return ms <= limit + FLOAT_EPS_MS


def _stats(signed_ms):
    values = sorted(abs(d) for d in signed_ms)
    n = len(values)
    return {
        "n": n,
        "mean_ms": round(statistics.mean(values), 1) if n else None,
        "median_ms": round(statistics.median(values), 1) if n else None,
        "p90_ms": round(values[math.ceil(0.9 * n) - 1], 1) if n else None,
        "max_ms": round(values[-1], 1) if n else None,
        "within50": sum(_within(d, 50) for d in values),
        "within100": sum(_within(d, 100) for d in values),
        "within150": sum(_within(d, 150) for d in values),
        "over200": sum(not _within(d, 200) for d in values),
        "over250": sum(not _within(d, 250) for d in values),
    }


def score(flat_times, labels, *, expected_count=None, syllables=None,
          issues=(), comparable=True):
    """Score available high-confidence labels, without fixing or hiding bad inputs."""
    problems = list(issues)
    if not isinstance(flat_times, (list, tuple)):
        flat_times = []
        problems.append("prediction is not an array")
    if not flat_times:
        problems.append("no predicted starts")
    if expected_count is not None and len(flat_times) != expected_count:
        problems.append(f"expected {expected_count} starts, got {len(flat_times)}")
    strict = bool(flat_times)
    for i, t in enumerate(flat_times):
        if not _valid_time(t):
            problems.append(f"invalid predicted start at index {i}")
            strict = False
        elif i > 0 and _valid_time(flat_times[i - 1]) and t <= flat_times[i - 1]:
            problems.append(f"non-strict predicted starts at indices {i-1}, {i}")
            strict = False

    if not isinstance(labels, list):
        labels = []
        problems.append("gold labels are not an array")
    n_high = 0
    prev_i, prev_t = -1, -1
    raw = []
    for pos, row in enumerate(labels):
        if not isinstance(row, dict):
            problems.append(f"invalid gold row {pos}")
            continue
        confidence = row.get("conf")
        n_high += int(confidence == "high")
        i, t = row.get("i"), row.get("t")
        if (type(i) is not int or i < 0 or not _valid_time(t) or
                confidence not in ("high", "low") or
                (expected_count is not None and i >= expected_count)):
            problems.append(f"invalid gold row {pos}")
            continue
        if i <= prev_i or t <= prev_t:
            problems.append(f"gold indices or starts not strictly increasing at row {pos}")
            continue
        prev_i, prev_t = i, t
        if syllables is not None and row.get("syl") != syllables[i]:
            problems.append(f"gold syllable does not match verse text at index {i}")
            continue
        if confidence == "high" and comparable and i < len(flat_times) and _valid_time(flat_times[i]):
            delta_ms = (flat_times[i] - t) * 1000
            if math.isfinite(delta_ms):
                raw.append(delta_ms)
            else:
                problems.append(f"unrepresentable error at index {i}")
    if not n_high:
        problems.append("no high-confidence gold labels")
    if len(raw) != n_high:
        problems.append(f"scored {len(raw)} of {n_high} high-confidence gold labels")

    r = _stats(raw)
    r.update(expected_high=n_high, monotonic=strict, issues=problems,
             deltas_ms=[round(d) for d in raw], deltas_ms_exact=raw)
    r["status"] = ("ABSTAIN_INPUT" if problems else
                   "OVER_GOLD_MAX" if r["over250"] else "WITHIN_GOLD_MAX_ONLY")
    return r


def pooled(results):
    return _stats([d for r in results for d in r.get("deltas_ms_exact", r.get("deltas_ms", []))])


def score_case(verse, timing, labels, *, errors=()):
    # Lazy import keeps the numerical scorer independent of numpy and the aligner.
    from align_chapter import syllabify_verse

    problems = list(errors)
    expected, predicted = [], []
    comparable = True
    halves = syllabify_verse(verse) if verse is not None else {}
    for key in ("s1", "s2"):
        ref = [s["syl"] for s in halves.get(key, [])]
        times = timing.get(key) if isinstance(timing, dict) else None
        expected.extend(ref)
        if not ref or not isinstance(times, list) or len(times) != len(ref):
            actual = len(times) if isinstance(times, list) else "missing"
            problems.append(f"{key}: expected {len(ref)} syllable starts, got {actual}")
            comparable = False
        if isinstance(times, list):
            predicted.extend(times)
    return score(predicted, labels, expected_count=len(expected) if verse is not None else None,
                 syllables=expected if verse is not None else None,
                 issues=problems, comparable=comparable)


def evaluate(gold, verses_dir, timing_dir=None):
    if not isinstance(gold, dict):
        raise ValueError("gold verses must be keyed by verse id")
    rows = []
    for vid, entry in gold.items():
        labels = entry.get("labels") if isinstance(entry, dict) else None
        if not isinstance(vid, str) or not vid or not all(
                c.isascii() and (c.isalnum() or c in "_-") for c in vid):
            rows.append(dict(id=vid, **score([], labels, issues=("bad verse id",))))
            continue
        issues = []
        verse = None
        timing = None
        try:
            verse = read_json(Path(verses_dir) / f"{vid}.json")
            if not isinstance(verse, dict) or verse.get("id") != vid:
                issues.append("verse JSON id does not match the gold key")
                verse = None
        except (OSError, ValueError):
            issues.append("verse text missing or unreadable")
        if timing_dir is not None:
            try:
                sidecar = read_json(Path(timing_dir) / f"{vid}_timing.json")
                if not isinstance(sidecar, dict) or sidecar.get("id") != vid:
                    issues.append("timing sidecar id does not match the gold key")
                else:
                    timing = sidecar.get("timing")
            except (OSError, ValueError):
                issues.append("timing sidecar missing or unreadable")
        elif verse is not None:
            timing = verse.get("timing")
        rows.append(dict(id=vid, **score_case(verse, timing, labels, errors=issues)))
    return rows


def gate_summary(rows):
    checked = [r for r in rows if r["status"] != "ABSTAIN_INPUT"]
    empirical_errors = [abs(d) for r in checked for d in r["deltas_ms_exact"]]
    complete = len(checked) == len(rows) and bool(empirical_errors)
    rejects = [r["id"] for r in checked if r["status"] == "OVER_GOLD_MAX"]
    mean_ok = bool(empirical_errors) and _within(statistics.mean(empirical_errors), D5_MEAN_MS)
    if not complete:
        status, exit_code = "ABSTAIN_INCOMPLETE", 2
    elif rejects or not mean_ok:
        status, exit_code = "FAIL_GOLD_BOUNDS", 1
    else:
        status, exit_code = "PASS_GOLD_BOUNDS_ONLY", 0
    return {
        "status": status,
        "exit_code": exit_code,
        "gold_verses": len(rows),
        "checked_verses": len(checked),
        "over_max_verses": rejects,
        "abstained_verses": [r["id"] for r in rows if r["status"] == "ABSTAIN_INPUT"],
        "expected_high": sum(r["expected_high"] for r in rows),
        "forensic_all_scored": pooled(rows),
        "valid_only": pooled(checked),
        "limits_ms": {"pooled_mean": D5_MEAN_MS, "each_verse_max": D5_MAX_MS},
        "p90_method": "nearest rank",
        "release_approval": "not assessed",
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--verses", default=ROOT / "verses" / "data")
    ap.add_argument("--timing", help="directory of <id>_timing.json sidecars")
    ap.add_argument("--json", action="store_true", help="print metrics, coverage and verdict as JSON")
    ap.add_argument("--report-only", action="store_true", help="exit 0 even when the benchmark fails or abstains")
    args = ap.parse_args(argv)
    try:
        rows = evaluate(load_gold(), args.verses, args.timing)
    except (OSError, KeyError, TypeError, ValueError) as exc:
        print(f"ABSTAIN_INCOMPLETE: cannot evaluate gold cohort: {type(exc).__name__}", file=sys.stderr)
        return 0 if args.report_only else 2
    s = gate_summary(rows)
    public_rows = [{k: v for k, v in r.items() if k not in ("deltas_ms", "deltas_ms_exact")} for r in rows]
    scope = "sidecars against frozen labels" if args.timing is not None else "committed timings against frozen labels"
    if args.json:
        print(json.dumps(dict(input_scope=scope, summary=s, verses=public_rows), ensure_ascii=False))
    else:
        print(scope)
        for r in rows:
            print(f"{r['id']} high={r['n']}/{r['expected_high']} mean={r['mean_ms']} ms "
                  f"median={r['median_ms']} ms p90={r['p90_ms']} ms max={r['max_ms']} ms "
                  f"±50={r['within50']} ±100={r['within100']} >250={r['over250']} "
                  f"strict={'yes' if r['monotonic'] else 'NO'} {r['status']}")
            for reason in r["issues"]:
                print(f"  - {reason}")
        print(f"forensic={s['forensic_all_scored']}")
        print(f"valid-only={s['valid_only']}  checked={s['checked_verses']}/{s['gold_verses']}")
        print(f"{s['status']} — numerical gold bounds only; no release/auto-approval verdict.")
    return 0 if args.report_only else s["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
