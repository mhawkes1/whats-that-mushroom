"""The sheet a reviewer is sent must be a sheet the merge step can read.

The pack went out as an .xlsx with headings written for a person --
"Agree? (Y/N)" rather than `AGREE` -- and `--merge` matched on the machine
names and read CSV only. So the returned file would not have merged, and
nothing would have said so until a consultant's work was sitting in an
attachment with nowhere to go.

That is the ingest fault again: a step that works only if somebody
remembers something. `LABELS` is now one definition used to write the
sheet and to read it back, and these tests round-trip the real file.
"""

from __future__ import annotations

import csv
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

openpyxl = pytest.importorskip("openpyxl", reason="the spreadsheet route needs openpyxl")

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import review_pack  # noqa: E402


@pytest.fixture
def sheet(tmp_path: Path) -> Path:
    out = tmp_path / "pack.xlsx"
    assert review_pack.xlsx(out) == 0
    return out


def test_every_heading_a_reviewer_sees_maps_back(sheet: Path) -> None:
    """The whole point. A heading nobody can resolve is a column of lost work."""
    book = openpyxl.load_workbook(sheet, read_only=True)
    headings = [c.value for c in next(book["Review"].iter_rows(max_row=1))]
    book.close()
    canonical = [review_pack._canonical(h) for h in headings]
    expected = [key for key, _, _ in review_pack.SHEET]
    assert canonical == expected


def test_the_columns_the_merge_needs_all_survive(sheet: Path) -> None:
    rows = review_pack._read_returned(sheet)
    needed = {"species_key", "character", "AGREE", "CORRECTED_states",
              "REVIEW_notes", "REVIEWER", "REVIEW_DATE"}
    assert needed <= set(rows[0]), sorted(needed - set(rows[0]))
    assert len(rows) == sum(1 for _ in csv.DictReader(review_pack.PACK.open(encoding="utf-8")))


def test_the_two_headings_that_collide_resolve_the_right_way() -> None:
    """`character` is a machine column; `Character` is the label for
    `character_label`. Same word, different case. The merge keys on the
    first, so getting this backwards silently drops every correction."""
    assert review_pack._canonical("character") == "character"
    assert review_pack._canonical("Character") == "character_label"


def test_a_reviewer_who_retypes_a_heading_is_not_refused() -> None:
    """A spreadsheet comes back through Excel and a person."""
    for written, canonical in [
        ("Agree? (Y/N)", "AGREE"), ("  agree? (y/n) ", "AGREE"),
        ("AGREE", "AGREE"), ("Corrected states", "CORRECTED_states"),
        ("Notes", "REVIEW_notes"), ("Species", "scientific_name"),
        ("REVIEWER", "REVIEWER"), ("species_key", "species_key"),
    ]:
        assert review_pack._canonical(written) == canonical, written


def _merge_a_correction(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                        suffix: str) -> list[dict[str, str]]:
    """Fill one row in, merge it, and hand back the worksheet."""
    worksheet = tmp_path / "worksheet.csv"
    shutil.copy(review_pack.WORKSHEET, worksheet)
    monkeypatch.setattr(review_pack, "WORKSHEET", worksheet)

    pack = tmp_path / f"returned{suffix}"
    if suffix == ".xlsx":
        assert review_pack.xlsx(pack) == 0
        book = openpyxl.load_workbook(pack)
        ws = book["Review"]
        cols = {c.value: i + 1 for i, c in enumerate(next(ws.iter_rows(max_row=1)))}
        ws.cell(row=2, column=cols["Agree? (Y/N)"], value="N")
        ws.cell(row=2, column=cols["Corrected states"], value="Swollen but no cup")
        ws.cell(row=2, column=cols["Notes"], value="checked in the field")
        ws.cell(row=2, column=cols["REVIEWER"], value="Chris Knowles")
        book.save(pack)
        key = (ws.cell(row=2, column=cols["species_key"]).value,
               ws.cell(row=2, column=cols["character"]).value)
        book.close()
    else:
        rows = list(csv.DictReader(review_pack.PACK.open(encoding="utf-8")))
        rows[0]["AGREE"] = "N"
        rows[0]["CORRECTED_states"] = "Swollen but no cup"
        rows[0]["REVIEW_notes"] = "checked in the field"
        rows[0]["REVIEWER"] = "Chris Knowles"
        with pack.open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        key = (rows[0]["species_key"], rows[0]["character"])

    assert review_pack.merge(pack) == 0
    out = list(csv.DictReader(worksheet.open(encoding="utf-8")))
    return [r for r in out if (r["species_key"], r["character"]) == key] + out


@pytest.mark.parametrize("suffix", [".xlsx", ".csv"])
def test_a_correction_comes_back_from_either_format(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, suffix: str
) -> None:
    hit, *rest = _merge_a_correction(tmp_path, monkeypatch, suffix)
    assert hit["REVIEW_states"] == "Swollen but no cup"
    assert hit["REVIEWER"] == "Chris Knowles"
    assert hit["REVIEW_notes"] == "checked in the field"


def test_merging_does_not_touch_a_row_outside_the_pack(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`character_states.py import` is authoritative and would wipe them, so
    the merge must leave every uncovered row exactly as it was."""
    before = {
        (r["species_key"], r["character"]): r["REVIEW_states"]
        for r in csv.DictReader(review_pack.WORKSHEET.open(encoding="utf-8"))
    }
    covered = {
        (r["species_key"], r["character"])
        for r in csv.DictReader(review_pack.PACK.open(encoding="utf-8"))
    }
    _, *after_rows = _merge_a_correction(tmp_path, monkeypatch, ".xlsx")
    for row in after_rows:
        key = (row["species_key"], row["character"])
        if key not in covered:
            assert row["REVIEW_states"] == before[key], f"{key} changed and is not in the pack"


def test_the_sheet_says_how_many_rows_unblock_a_launch(sheet: Path) -> None:
    """The Read me quotes the tier 1 count, computed rather than typed."""
    tier_one = sum(
        1 for r in csv.DictReader(review_pack.PACK.open(encoding="utf-8"))
        if r["PRIORITY"] == "1"
    )
    book = openpyxl.load_workbook(sheet, read_only=True)
    text = " ".join(
        str(v) for row in book["Read me"].iter_rows(values_only=True)
        for v in row if v is not None
    )
    book.close()
    assert f"first {tier_one} rows" in text
