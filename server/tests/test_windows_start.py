"""`docs/WINDOWS-START.md` is the from-nothing route for somebody who has
never opened a terminal, and step 4 tells them where to put a 337 MB file.

It said `ml\\runs\\baseline\\` until 2026-11-21, months after `config.py`
stopped reading that folder. Following it put the model somewhere nothing
loads -- and that failure is silent in the worst way: the app starts, the
stub answers, every screen looks healthy, and every species name is a
deterministic fake. It was found with Martin mid-install.

So the path is no longer written by hand. It is read from the `RUN`
constant the server actually uses, and the species count from the
taxonomy, with no expected value restated here.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))

from app.config import RUN, settings  # noqa: E402

GUIDE = ROOT / "docs" / "WINDOWS-START.md"


@pytest.fixture(scope="module")
def guide() -> str:
    return GUIDE.read_text(encoding="utf-8")


def _windows_path() -> str:
    """`ml\\runs\\run5\\`, as the guide has to spell it."""
    return "\\".join(RUN.relative_to(ROOT).parts) + "\\"


def test_it_sends_the_model_to_the_run_the_server_serves(guide: str) -> None:
    assert _windows_path() in guide, (
        f"the guide must name {_windows_path()}; config.py serves {RUN}"
    )


def test_it_does_not_still_name_a_run_that_is_not_served(guide: str) -> None:
    """Any other `ml\\runs\\<something>\\` in an install instruction is the
    fault this file exists for. The one exception is prose explaining that
    the old path was wrong, which names it inside a quote block."""
    named = {
        m.group(1)
        for m in re.finditer(r"ml\\runs\\([A-Za-z0-9._-]+)\\", guide)
    }
    assert named == {RUN.name}, (
        f"the guide gives install paths for {sorted(named)}; only {RUN.name} is served"
    )


def test_it_states_how_many_species_the_model_names(guide: str) -> None:
    n = len(json.loads(settings.taxonomy_path.read_text(encoding="utf-8"))["species"])
    assert f"{n} species" in guide, (
        f"the sample output should show {n} species, which is what the app prints"
    )


def test_it_asks_for_the_files_that_are_actually_missing(guide: str) -> None:
    """`labels.json` and `calibration.json` are committed for this run, so
    telling somebody to copy 'all three' sends them looking for two files
    that are already in the download."""
    for small in ("labels.json", "calibration.json"):
        assert (RUN / small).exists(), f"{small} is no longer committed; the guide needs updating"
    assert "copy in **all three** files" not in guide
