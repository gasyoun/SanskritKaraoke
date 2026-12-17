"""Run the dependency-free authoring regressions in the existing pytest CI lane."""
from pathlib import Path
import subprocess


def test_verse_input_node_regressions():
    root = Path(__file__).resolve().parents[1]
    subprocess.run(['node', '--test', 'tests/verse_input.test.mjs'], cwd=root, check=True)
