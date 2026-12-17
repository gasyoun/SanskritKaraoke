"""Independent synthetic controls for the numerical gold gate, no audio/models."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from align_chapter import syllabify_verse  # noqa: E402
from eval_gold_attacks import evaluate, gate_summary, main, pooled, score, score_case  # noqa: E402


def labels():
    return [{"i": i, "t": float(i + 1), "syl": f"s{i}", "conf": "high"} for i in range(4)]


def for_gate(prediction, gold=None):
    return dict(id="synthetic", **score(prediction, gold if gold is not None else labels(),
                                      expected_count=4))


class GoldControls(unittest.TestCase):
    def test_numeric_boundaries_pass_but_release_is_never_certified(self):
        r = for_gate([1.05, 2.1, 3.1, 4.15])
        g = gate_summary([r])
        self.assertEqual(r["within50"], 1)
        self.assertEqual(r["within100"], 3)
        self.assertEqual(r["p90_ms"], 150)
        self.assertEqual(g["status"], "PASS_GOLD_BOUNDS_ONLY")
        self.assertEqual(g["release_approval"], "not assessed")
        self.assertEqual(g["exit_code"], 0)

    def test_single_severe_error_cannot_hide_in_low_mean(self):
        r = for_gate([1, 2, 3.251, 4])
        self.assertLess(r["mean_ms"], 100)
        self.assertEqual(r["over250"], 1)
        g = gate_summary([r])
        self.assertEqual(g["status"], "FAIL_GOLD_BOUNDS")
        self.assertEqual(g["over_max_verses"], ["synthetic"])
        self.assertEqual(g["exit_code"], 1)

    def test_rounded_mean_cannot_cross_bound(self):
        r = for_gate([1.10004, 2.10004, 3.10004, 4.10004])
        self.assertEqual(r["mean_ms"], 100)
        self.assertEqual(pooled([r])["within100"], 0)
        self.assertEqual(gate_summary([r])["exit_code"], 1)

    def test_equal_and_reversed_starts_abstain_but_keep_forensic_errors(self):
        for prediction in ([1, 2, 2, 4], [1, 3, 2, 4]):
            r = for_gate(prediction)
            self.assertFalse(r["monotonic"])
            self.assertTrue(any("non-strict" in m for m in r["issues"]))
            g = gate_summary([r])
            self.assertEqual(g["status"], "ABSTAIN_INCOMPLETE")
            self.assertEqual(g["forensic_all_scored"]["n"], 4)
            self.assertEqual(g["valid_only"]["n"], 0)
            self.assertEqual(g["exit_code"], 2)

    def test_partial_timing_that_matches_all_high_labels_still_abstains(self):
        gold = labels()
        gold[-1]["conf"] = "low"
        r = for_gate([1, 2, 3], gold)
        self.assertEqual(r["n"], r["expected_high"])
        self.assertEqual(r["within50"], 3)
        self.assertEqual(gate_summary([r])["exit_code"], 2)

    def test_invalid_numeric_starts_and_empty_gold_never_pass(self):
        for invalid in (None, False, -0.1, float("nan"), float("inf"), "1"):
            with self.subTest(invalid=invalid):
                r = for_gate([invalid, 2, 3, 4])
                self.assertEqual(r["n"], 3)
                self.assertEqual(gate_summary([r])["exit_code"], 2)
        self.assertEqual(gate_summary([for_gate([1, 2, 3, 4], [])])["exit_code"], 2)
        self.assertEqual(gate_summary([])["exit_code"], 2)

    @staticmethod
    def verse():
        verse = {"id": "synthetic", "s1": "रामः", "s2": "सीता"}
        ref = syllabify_verse(verse)
        gold = [
            {"i": i, "t": i + 1.0, "syl": syl["syl"], "conf": "high"}
            for i, syl in enumerate(ref["s1"] + ref["s2"])
        ]
        return verse, gold

    def test_wrong_half_counts_never_zip_to_an_apparent_perfect_score(self):
        verse, gold = self.verse()
        r = score_case(verse, {"s1": [1], "s2": [2, 3, 4]}, gold)
        self.assertIn("s1: expected 2 syllable starts, got 1", r["issues"])
        self.assertEqual(r["n"], 0)
        self.assertEqual(r["status"], "ABSTAIN_INPUT")

    def test_repeated_gold_index_and_wrong_text_are_rejected(self):
        verse, gold = self.verse()
        gold[1]["i"] = gold[0]["i"]
        gold[2]["syl"] = "unmatched"
        r = score_case(verse, {"s1": [1, 2], "s2": [3, 4]}, gold)
        self.assertTrue(any("strictly increasing" in m for m in r["issues"]))
        self.assertTrue(any("does not match verse text" in m for m in r["issues"]))
        self.assertEqual(r["status"], "ABSTAIN_INPUT")

    def test_absent_or_wrong_id_sidecar_does_not_fall_back_to_committed_timing(self):
        verse, labels_here = self.verse()
        verse["timing"] = {"s1": [1, 2], "s2": [3, 4]}
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            side = root / "sidecars"
            side.mkdir()
            (root / "synthetic.json").write_text(json.dumps(verse), encoding="utf-8")
            gold = {"synthetic": {"labels": labels_here}}
            summary = gate_summary(evaluate(gold, root))
            self.assertEqual(summary["exit_code"], 0)
            for blob in (None, {"id": "other", "timing": verse["timing"]},
                         {"timing": verse["timing"]}):
                if blob is not None:
                    (side / "synthetic_timing.json").write_text(json.dumps(blob), encoding="utf-8")
                scores = evaluate(gold, root, side)
                self.assertEqual(scores[0]["n"], 0)
                self.assertEqual(gate_summary(scores)["exit_code"], 2)
            with patch("eval_gold_attacks.load_gold", return_value=gold), patch("builtins.print"):
                argv = ["--verses", str(root), "--timing", str(side)]
                self.assertEqual(main(argv), 2)
                self.assertEqual(main([*argv, "--report-only"]), 0)


if __name__ == "__main__":
    unittest.main()
