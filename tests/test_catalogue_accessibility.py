"""Accessibility regression for the four controls on the public verse catalogue."""

from collections import Counter
from html.parser import HTMLParser
from pathlib import Path


class _CatalogueForm(HTMLParser):
    def __init__(self):
        super().__init__()
        self.controls = Counter()
        self.labels = Counter()
        self.label_target = None
        self.label_text = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in {"input", "select"} and attrs.get("id"):
            self.controls[attrs["id"]] += 1
        if tag == "label":
            self.label_target = attrs.get("for")
            self.label_text = []

    def handle_data(self, data):
        if self.label_target is not None:
            self.label_text.append(data)

    def handle_endtag(self, tag):
        if tag == "label":
            if self.label_target and "".join(self.label_text).strip():
                self.labels[self.label_target] += 1
            self.label_target = None
            self.label_text = []


def test_catalogue_filters_have_associated_text_labels():
    page = Path(__file__).resolve().parents[1] / "catalogue.html"
    parser = _CatalogueForm()
    parser.feed(page.read_text(encoding="utf-8"))
    parser.close()
    for control in ("search-input", "filter-meter", "filter-difficulty", "sort-select"):
        assert parser.controls[control] == 1, control
        assert parser.labels[control] == 1, control
