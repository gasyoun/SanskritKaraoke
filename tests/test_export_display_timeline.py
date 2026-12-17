"""Run the pure timed MP4 display-window policy in the existing Node runtime."""
from pathlib import Path
import subprocess


def test_export_display_timeline():
    root = Path(__file__).resolve().parents[1]
    subprocess.run(
        ["node", "--test", str(root / "tests" / "js" / "export-display-timeline.test.mjs")],
        cwd=root,
        check=True,
    )
