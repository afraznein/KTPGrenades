"""Both changelogs: every release heading is dated, newest first.

An undated `[Unreleased]` block sat above a later release for months and read
as the newest state of the plugin.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
CHANGELOGS = ["CHANGELOG_Loadout.md", "CHANGELOG_Damage.md"]
HEADING = re.compile(r"^## \[(?P<label>[^\]]+)\](?: - (?P<date>\d{4}-\d{2}-\d{2}))?\s*$")


def headings(name: str) -> list[tuple[str, str | None]]:
    text = (REPO_ROOT / name).read_text(encoding="utf-8")
    found = []
    for line in text.splitlines():
        m = HEADING.match(line)
        if m:
            found.append((m.group("label"), m.group("date")))
    return found


@pytest.mark.parametrize("name", CHANGELOGS)
def test_has_release_headings(name):
    assert len(headings(name)) >= 2, f"{name}: no '## [x] - date' headings found"


@pytest.mark.parametrize("name", CHANGELOGS)
def test_every_heading_is_dated(name):
    undated = [label for label, date in headings(name) if date is None]
    assert not undated, f"{name}: undated headings {undated}"


@pytest.mark.parametrize("name", CHANGELOGS)
def test_headings_are_newest_first(name):
    dated = [(label, date) for label, date in headings(name) if date]
    out_of_order = [
        (a, b) for a, b in zip(dated, dated[1:]) if b[1] > a[1]
    ]
    assert not out_of_order, f"{name}: older entry above newer: {out_of_order}"
