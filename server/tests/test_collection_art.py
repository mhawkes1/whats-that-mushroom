"""The Fungarium's draft art, and the properties that are not decoration.

The Fungarium is parked and `app/src/lib/collection.ts` is imported by no
screen, so none of this ships yet. These pin the decisions rather than the
pixels, because the decisions are the part that would quietly come undone
when somebody picks the feature back up.
"""
from __future__ import annotations

import importlib.util
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
SCRIPT = ROOT / "scripts" / "build_collection_art.py"
MARK = ROOT / "docs" / "logo" / "mark.py"
WALL = ROOT / "docs" / "design" / "collection" / "wall.html"


def _module():
    spec = importlib.util.spec_from_file_location("collection_art", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_there_is_only_one_mushroom_drawing():
    """The silhouette imports the mark's geometry; it does not restate it.

    A second drawing is the fault this project keeps meeting -- the ebook's
    field data, the walkthrough's palette -- two hand-kept copies of one
    thing drifting apart. Here the drift shows as a slightly different
    mushroom on the two surfaces a user sees most, which is why the check
    is that the path data does not appear in this file at all.
    """
    source = SCRIPT.read_text(encoding="utf-8")
    assert re.search(r"from mark import[^\n]*\bCAP\b", source)

    # The cap's opening curve, lifted from the mark. If it is ever pasted
    # in here, this fails and the paste is the thing to undo.
    cap = re.search(r'CAP = \("([^"]+)"', MARK.read_text(encoding="utf-8"))
    assert cap, "mark.py no longer declares CAP as a string"
    assert cap.group(1) not in source

    mod = _module()
    assert mod.CAP in mod.silhouette("#000000")


def test_the_placeholder_count_never_grows_with_the_label_space():
    """Placeholders finish a row; they do not stand for the remainder.

    Drawn one per unfound species this wall is 265 empty boxes behind six
    real ones, which is "6 of 271 found" arriving as a picture instead of a
    number -- and `collection.ts` rules that out on the home screen for the
    reason that ten entries on the list can kill you.
    """
    mod = _module()
    for found in range(0, 40):
        n = mod.empty_slots(found)
        assert 0 < n <= 2 * mod.COLUMNS
        assert (found + n) % mod.COLUMNS == 0, "a row is left ragged"


def test_an_unfound_species_is_never_named():
    mod = _module()
    slot = mod.unseen_card(mod.silhouette("#dde3d6"))
    assert "<p" not in slot, "a placeholder card has gained a text line"
    for word in ("Amanita", "Death", "species", "Toxic"):
        assert word not in slot


def test_rule_one_reaches_the_card():
    """`NO_RECORDED_TOXICITY` has no entry, exactly as `hazardLabel` has
    none -- the card shows a name and nothing else. An entry added here
    "for completeness" is the rule broken on the surface `collection.ts`
    calls the one people screenshot.
    """
    mod = _module()
    assert "NO_RECORDED_TOXICITY" not in mod.HAZARD
    assert set(mod.HAZARD) == {"DEADLY", "SERIOUS", "TOXIC"}

    html = WALL.read_text(encoding="utf-8")
    # Both directions of rule 1, over every word the page renders.
    text = re.sub(r"<[^>]+>|data:image/[^\"]+", " ", html)
    for claim in ("edible", "safe to eat", "inedible", "choice",
                  "not assessed"):
        assert claim not in text.lower(), f"the wall says {claim!r}"


def test_the_draft_says_the_photographs_are_not_identified():
    """Six of Martin's photographs sit beside six species names that were
    chosen arbitrarily. Unsaid, the page is a field guide pairing a picture
    with a name -- the exact claim the whole design refuses to make.
    """
    html = WALL.read_text(encoding="utf-8")
    assert "is not an identification" in html
    assert "parked" in html


def test_the_wall_is_one_file_and_stays_sendable():
    html = WALL.read_text(encoding="utf-8")
    assert 'src="data:image/jpeg;base64,' in html
    assert not re.search(r'src="(?!data:)', html), "a linked asset would break"
    assert len(html) < 400_000, f"{len(html):,} bytes is too big to send"
