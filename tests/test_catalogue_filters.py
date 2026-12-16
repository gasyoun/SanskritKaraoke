"""Run the catalogue's actual language and filter handlers with a small offline DOM."""

import re
import subprocess
from pathlib import Path


CATALOGUE = Path(__file__).resolve().parents[1] / "catalogue.html"
NODE_PROBE = r"""
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const grid = {
  cards: [],
  set innerHTML(_value) { this.cards = []; },
  appendChild(card) { this.cards.push(card); }
};
const controls = {
  "catalog-grid": grid,
  "search-input": {value: "needle"},
  "filter-meter": {value: "anushtubh"},
  "filter-difficulty": {value: "2"},
  "sort-select": {value: "title"}
};
const verse = (id, title, meter = "anushtubh", difficulty = 2, tags = ["needle"]) => ({
  id, title: {ru: title + " RU", en: title + " EN"}, meter, difficulty, tags
});
const app = vm.createContext({
  LANG: "ru",
  setLang(lang) { app.LANG = lang; },
  document: {
    getElementById(id) { return controls[id]; },
    createElement() { return {}; }
  },
  window: {addEventListener() {}},
  verses: [
    verse("zulu", "Zulu"),
    verse("other-meter", "Beta", "trishtubh"),
    verse("other-difficulty", "Gamma", "anushtubh", 3),
    verse("other-query", "Delta", "anushtubh", 2, []),
    verse("alpha", "Alpha")
  ]
});
vm.runInContext(fs.readFileSync(0, "utf8"), app);
const run = source => vm.runInContext(source, app);
const visible = () => grid.cards.map(card => card.href);
const expected = ["student.html?id=alpha", "student.html?id=zulu"];

run("allVerses = verses; filterVerses()");
assert.deepEqual(visible(), expected, "fixture should exercise all filters and title sort");
assert.match(grid.cards[0].innerHTML, /Alpha RU/);

run("toggleLang()");
assert.equal(app.LANG, "en");
assert.deepEqual(visible(), expected, "language toggle must keep filtered and sorted results");
assert.match(grid.cards[0].innerHTML, /Alpha EN/);

run("toggleLang()");
assert.equal(app.LANG, "ru");
assert.deepEqual(visible(), expected);
assert.match(grid.cards[0].innerHTML, /Alpha RU/);

controls["search-input"].value = "no-match";
run("filterVerses(); toggleLang()");
assert.deepEqual(visible(), [], "changing language must not resurrect excluded verses");
"""


def test_catalogue_language_toggle_preserves_search_filters_and_sort():
    html = CATALOGUE.read_text(encoding="utf-8")
    script = next(
        script
        for script in re.findall(r"<script>(.*?)</script>", html, flags=re.DOTALL)
        if "function filterVerses()" in script and "function toggleLang()" in script
    )
    result = subprocess.run(
        ["node", "-e", NODE_PROBE],
        input=script,
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert result.returncode == 0, result.stderr
