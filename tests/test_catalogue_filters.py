"""Run the catalogue's actual language and filter handlers with a small offline DOM."""

import subprocess
from html.parser import HTMLParser
from pathlib import Path


CATALOGUE = Path(__file__).resolve().parents[1] / "catalogue.html"
NODE_SETUP = r"""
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

"""

LANGUAGE_PROBE = r"""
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


SEARCH_PROBE = r"""
const setSearch = (value, ids) => {
  controls["search-input"].value = value;
  run("filterVerses()");
  assert.deepEqual(visible(), ids.map(id => "student.html?id=" + id), JSON.stringify(value));
};

app.verses = [
  verse("bhg_2_47", "Bhagavad Gita"),
  verse("with-macron", "Vidyā dadāti"),
  verse("without-macron", "Vidya dadāti"),
  verse("tag-match", "Another verse", "anushtubh", 2, ["pa\u0304t\u0323ha\u00a0  test"])
];
run("allVerses = verses");
setSearch("  bhg_2_47  ", ["bhg_2_47"]);
setSearch("vidyā dadāti", ["with-macron"]);
setSearch("vidyā dadāti".normalize("NFD"), ["with-macron"]);
setSearch("  VIDYĀ  dadāti  ", ["with-macron"]);
setSearch("vidya dadāti", ["without-macron"]);
setSearch("pāṭha test", ["tag-match"]);
setSearch("not-found", []);
"""


class _InlineScripts(HTMLParser):
    def __init__(self):
        super().__init__()
        self.scripts = []
        self._parts = None

    def handle_starttag(self, tag, attrs):
        if tag == "script" and "src" not in dict(attrs):
            self._parts = []

    def handle_data(self, data):
        if self._parts is not None:
            self._parts.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self._parts is not None:
            self.scripts.append("".join(self._parts))
            self._parts = None


def _run_catalogue_probe(probe):
    parser = _InlineScripts()
    parser.feed(CATALOGUE.read_text(encoding="utf-8"))
    parser.close()
    script = next(
        script
        for script in parser.scripts
        if "function filterVerses()" in script and "function toggleLang()" in script
    )
    result = subprocess.run(
        ["node", "-e", NODE_SETUP + probe],
        input=script,
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert result.returncode == 0, result.stderr


def test_catalogue_language_toggle_preserves_search_filters_and_sort():
    _run_catalogue_probe(LANGUAGE_PROBE)


def test_catalogue_search_handles_canonical_diacritics_and_extra_spaces():
    _run_catalogue_probe(SEARCH_PROBE)
