"""Golden SRT/VTT from committed bhg_2_47 timing fixture (H3261)."""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tools" / "fixtures"


def test_export_captions_matches_golden(tmp_path: Path) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    cmd = [
        "node",
        str(ROOT / "tools" / "export_captions.mjs"),
        str(ROOT / "verses" / "data" / "bhg_2_47.json"),
        "--timing",
        str(FIXTURES / "bhg_2_47_timing.json"),
        "--out",
        str(tmp_path),
    ]
    subprocess.run(cmd, check=True, cwd=ROOT, encoding="utf-8")
    got_srt = (tmp_path / "bhg_2_47.srt").read_text(encoding="utf-8")
    got_vtt = (tmp_path / "bhg_2_47.vtt").read_text(encoding="utf-8")
    want_srt = (FIXTURES / "bhg_2_47.srt").read_text(encoding="utf-8")
    want_vtt = (FIXTURES / "bhg_2_47.vtt").read_text(encoding="utf-8")
    assert got_srt == want_srt
    assert got_vtt == want_vtt
    assert got_vtt.startswith("WEBVTT")
    assert "kar" in got_srt
    assert " --> " in got_srt


def _export_synthetic(tmp_path: Path, timing: dict) -> subprocess.CompletedProcess:
    verse = tmp_path / "rounding.json"
    verse.write_text(
        json.dumps({"s1": "अ इ उ", "s2": "ए", "timing": timing}),
        encoding="utf-8",
    )
    return subprocess.run(
        ["node", str(ROOT / "tools" / "export_captions.mjs"), str(verse),
         "--out", str(tmp_path / "captions")],
        capture_output=True, encoding="utf-8", cwd=ROOT,
    )


def _read_cues(path: Path, separator: str) -> list[tuple[int, int, str]]:
    text = path.read_text(encoding="utf-8")
    if separator == ".":
        assert text.startswith("WEBVTT\n\n")
        text = text.removeprefix("WEBVTT\n\n")

    def millis(stamp: str) -> int:
        fields = re.fullmatch(
            rf"(\d{{2,}}):([0-5]\d):([0-5]\d){re.escape(separator)}(\d{{3}})",
            stamp,
        )
        assert fields is not None, stamp
        h, m, s, ms = map(int, fields.groups())
        return ((h * 60 + m) * 60 + s) * 1000 + ms

    cues = []
    for i, block in enumerate(text.strip().split("\n\n"), 1):
        idx, interval, line = block.split("\n")
        assert int(idx) == i
        start, end = map(millis, interval.split(" --> "))
        assert end > start
        cues.append((start, end, line))
    assert [start for start, _, _ in cues] == sorted(start for start, _, _ in cues)
    return cues


def test_export_captions_carries_milliseconds_and_preserves_order(tmp_path: Path) -> None:
    result = _export_synthetic(tmp_path, {"s1": [1.9989, 1.9996, 2.0006], "s2": [59.9996]})
    assert result.returncode == 0, result.stderr
    out = tmp_path / "captions"
    expected = [
        (1999, 2000, "a"),
        (2000, 2001, "i"),
        (2001, 2401, "u"),
        (60000, 60500, "e"),
    ]
    assert _read_cues(out / "rounding.srt", ",") == expected
    assert _read_cues(out / "rounding.vtt", ".") == expected


def test_export_captions_reports_unrepresentable_interval(tmp_path: Path) -> None:
    # The first interval has 0.3 ms duration, but both boundaries round to 2000 ms.
    result = _export_synthetic(tmp_path, {"s1": [1.9996, 1.9999, 2.0006], "s2": [59.9996]})
    assert result.returncode != 0
    assert "Caption cue 1: start and end round to 2000 ms" in result.stderr
    assert not (tmp_path / "captions").exists()
