"""Evaluate actual timing-gate logic without loading an audio model."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
module = types.SimpleNamespace(
    align_verse=lambda *args, **kwargs: None,
    syllabify_verse=lambda verse: None,
    _load_params=lambda: {},
    AUDIO_EXTS=(".mp3",),
)
spec = importlib.util.spec_from_file_location("eval_alignment", ROOT / "tools/eval_alignment.py")
gate = importlib.util.module_from_spec(spec)
with patch.dict(sys.modules, {"align_chapter": module}):
    spec.loader.exec_module(gate)
GOLD = json.loads((ROOT / "tests/fixtures/h5227_gold_attacks.json").read_text(encoding="utf-8"))

class TimingGateTest(unittest.TestCase):
    def setUp(self):
        self.ref = [label["t"] for label in GOLD["verses"]["subh_2745"]["labels"]]

    def test_real_hand_label_control(self):
        self.assertEqual(gate.compare_timings(self.ref, self.ref, .05)[:2], (32, 32))

    def test_wrong_lengths(self):
        for value in ([], self.ref[:1], self.ref[:16], self.ref + [99]):
            with self.subTest(length=len(value)), self.assertRaisesRegex(ValueError, "count"):
                gate.compare_timings(self.ref, value, .05)

    def test_invalid_structure(self):
        for tail in (float("nan"), float("inf"), "3", True, self.ref[-2], -10):
            with self.subTest(tail=tail), self.assertRaises(ValueError):
                gate.compare_timings(self.ref, self.ref[:-1] + [tail], .05)

    def run_gate(self, mode, coverage="manifest"):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            for name in ("valid", "invalid"):
                data = {"id": name, "timing": {"s1": self.ref, "s2": [55], "auto_generated": False}}
                if not (name == "invalid" and mode == "missing-verse"):
                    (root / (name + ".json")).write_text(json.dumps(data), encoding="utf-8")
                if mode != "no-audio" and not (name == "invalid" and mode == "partial-audio"):
                    (root / (name + ".mp3")).touch()
            manifest = root / "manifest.json"
            manifest_ids = ["valid", "valid"] if mode == "duplicate-manifest" else ["valid", "invalid"]
            manifest.write_text(json.dumps({"verse_ids": manifest_ids}), encoding="utf-8")
            if mode == "duplicate-manifest-key":
                manifest.write_text('{"verse_ids":["valid","invalid"],"verse_ids":["valid"]}', encoding="utf-8")
            if mode == "unknown-manifest-field":
                manifest.write_text('{"verse_ids":["valid","invalid"],"unapproved":"extra"}', encoding="utf-8")
            if mode == "duplicate-reference-key":
                path = root / "invalid.json"
                v = path.read_text(encoding="utf-8")
                # A valid alias cannot mask an ambiguous canonical input file.
                (root / "invalid-alias.json").write_text(v, encoding="utf-8")
                path.write_text(v.replace('{"id": "invalid",', '{"id": "other", "id": "invalid",', 1), encoding="utf-8")
            if mode == "duplicate-reference":
                (root / "duplicate.json").write_text((root / "valid.json").read_text(encoding="utf-8"), encoding="utf-8")
            def align(audio, verse, *args, **kwargs):
                if verse["id"] == "invalid" and mode == "exception":
                    raise RuntimeError("synthetic alignment error")
                if verse["id"] == "invalid" and mode == "missing-side":
                    return {"timing": {"s1": self.ref}}
                if verse["id"] == "invalid" and mode == "negative-first":
                    return {"timing": {"s1": [-0.02] + self.ref[1:], "s2": [55]}}
                return {"timing": {"s1": self.ref, "s2": [55]}}
            args = ["gate", "--audio", work, "--verses", work, "--accept", ".4"]
            if coverage == "manifest":
                args.extend(["--manifest", str(manifest)])
            elif coverage == "subset":
                args.append("--subset")
            stream = io.StringIO()
            with patch.object(gate, "align_verse", side_effect=align) as worker, patch.object(sys, "argv", args):
                with contextlib.redirect_stdout(stream), self.assertRaises(SystemExit) as cm:
                    gate.main()
            if mode == "no-audio":
                worker.assert_not_called()
            return cm.exception.code, stream.getvalue()

    def test_failed_verse_and_missing_side_have_denominator(self):
        for mode in ("exception", "missing-side", "negative-first"):
            with self.subTest(mode=mode):
                status, output = self.run_gate(mode)
                self.assertEqual(status, 1)
                self.assertIn("Overall: 33/66", output)
                self.assertIn("1 PASS  1 FAIL", output)
                self.assertIn("NOT ACCEPTED", output)

    def test_no_audio_cannot_pass(self):
        self.assertEqual(self.run_gate("no-audio")[0], 1)

    def test_incomplete_manifest_cannot_score(self):
        for mode, marker in (("partial-audio", "Missing audio"), ("missing-verse", "Missing or unusable references"),
                             ("duplicate-manifest", "duplicate expected verse ID"), ("duplicate-reference", "duplicate reference IDs")):
            with self.subTest(mode=mode):
                status, output = self.run_gate(mode)
                self.assertEqual(status, 1)
                self.assertIn(marker, output)
                self.assertNotIn("Overall:", output)
                self.assertNotIn("✓ ACCEPTED", output)

    def test_ambiguous_json_refuses_before_any_alignment(self):
        for mode, marker in (("duplicate-manifest-key", "duplicate JSON key"),
                             ("unknown-manifest-field", "manifest schema"),
                             ("duplicate-reference-key", "invalid or ambiguous JSON")):
            with self.subTest(mode=mode):
                status, output = self.run_gate(mode)
                self.assertEqual(status, 1)
                self.assertIn(marker, output)
                self.assertNotIn("Overall:", output)
                self.assertNotIn("✓ ACCEPTED", output)

    def test_subset_is_diagnostic(self):
        status, output = self.run_gate("partial-audio", coverage="subset")
        self.assertEqual(status, 0)
        self.assertIn("Audio coverage: 1/2", output)
        self.assertIn("not full acceptance", output)
        self.assertNotIn("✓ ACCEPTED", output)

    def test_mode_is_required(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(self.run_gate("complete", coverage=None)[0], 2)

    def test_full_cli_positive(self):
        status, output = self.run_gate("complete")
        self.assertEqual(status, 0)
        self.assertIn("Overall: 66/66", output)
        self.assertIn("FULL MANIFEST sha256=", output)
        self.assertIn("✓ ACCEPTED", output)

if __name__ == "__main__":
    unittest.main()
