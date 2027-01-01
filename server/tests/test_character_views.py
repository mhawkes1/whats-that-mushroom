"""Every question has a decision about which photograph answers it.

A question is usually answered long after the mushroom has gone -- a spore
print takes two to twelve hours, a log entry reopens weeks later -- so the
user's own photographs are the only evidence left at the moment they are
asked. The client maps each character to the view that holds the answer.

The map has to be complete or a new character arrives with no decision made
and quietly shows nothing. It also has to be honest: `null` means the answer
is genuinely not in any frame, and a character mapped to a view that cannot
contain it invites somebody to answer from a picture that does not hold it.

Read as source rather than imported: `server/` and the client are separate
packages, and a test that cannot run is not a guard.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))

from app.characters import CHARACTERS  # noqa: E402

MAP = ROOT / "app" / "src" / "lib" / "characterViews.ts"
VIEWS = {"top", "side", "underside", "base"}


@pytest.fixture(scope="module")
def mapping() -> dict[str, str | None]:
    body = MAP.read_text(encoding="utf-8")
    block = body[body.index("VIEW_FOR_CHARACTER") : body.index("/** The photograph")]
    out: dict[str, str | None] = {}
    for key, value in re.findall(r"^\s*(\w+):\s*(?:'(\w+)'|null),", block, re.M):
        out[key] = value or None
    return out


def test_every_character_has_a_decision(mapping: dict[str, str | None]) -> None:
    missing = sorted(set(CHARACTERS) - set(mapping))
    assert not missing, (
        f"no view decided for {missing}. Pick the photograph that holds the "
        f"answer, or null if none does."
    )


def test_it_maps_nothing_the_catalogue_does_not_have(
    mapping: dict[str, str | None],
) -> None:
    extra = sorted(set(mapping) - set(CHARACTERS))
    assert not extra, f"{extra} are mapped and are not characters"


def test_every_view_named_is_one_the_capture_screen_offers(
    mapping: dict[str, str | None],
) -> None:
    named = {v for v in mapping.values() if v}
    assert named <= VIEWS, f"{sorted(named - VIEWS)} is not a photo slot"


def test_the_base_answers_the_check_that_matters_most(
    mapping: dict[str, str | None],
) -> None:
    """`volva` is the one `characters.py` calls the single most important
    check in mushroom foraging. It is also the reason the fourth slot
    exists, so if it ever stops pointing at the base, the slot has lost
    its purpose."""
    assert mapping["volva"] == "base"


def test_the_senses_and_the_cut_face_map_to_nothing(
    mapping: dict[str, str | None],
) -> None:
    for key in ("smell", "taste", "flesh_colour", "latex_colour", "habitat"):
        assert mapping[key] is None, (
            f"{key} cannot be answered from a stored photograph; showing one "
            f"invites an answer from a picture that does not hold it"
        )
