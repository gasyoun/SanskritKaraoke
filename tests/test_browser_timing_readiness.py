"""Run the browser export policy suite with the same Node as the existing caption tests."""
from pathlib import Path
import subprocess


def test_timing_readiness():
    root = Path(__file__).resolve().parents[1]
    subprocess.run(
        ["node", "--test", str(root / "tests" / "js" / "timing-readiness.test.mjs"),
         str(root / "tests" / "js" / "source-guard.test.mjs")],
        cwd=root,
        check=True,
    )
