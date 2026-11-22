"""The slice of the character table a mycologist has to check before launch.

`docs/character-states-worksheet.csv` is 1,363 rows over 271 species and
nobody is going to read it. This cuts it to the rows where an error can
change whether a user is warned about something that can kill them, in the
order they should be worked.

    python scripts/review_pack.py --emit     # -> docs/review-pack.csv
    python scripts/review_pack.py --xlsx     # -> docs/review-pack.xlsx
    python scripts/review_pack.py --merge <returned.csv|.xlsx>

**The spreadsheet a reviewer is actually sent is the .xlsx**, because a
consultant works in Excel and a CSV is mangled by half the mail clients
that carry it. Its headings are written for a person -- "Agree? (Y/N)",
not `AGREE` -- and that rename is exactly the kind of thing that silently
breaks the way back. So `LABELS` below is the ONE definition, used to
write the sheet and to read it again, and a test round-trips the real
file through `--merge`. Handing somebody a sheet the merge step cannot
read is the same fault as the ingest that lived only in shell history.

**Why these rows and not simply the dangerous species.** A state list is
used in both directions. For a DEADLY species, leaving a state off turns a
correct observation into a contradiction and pushes the lethal candidate
DOWN -- a false dismissal. For the harmless lookalike opposite it, the
error that matters is the mirror image: listing a state it does not show
means a user's answer fails to contradict it, so the safe species stays up
and the deadly one stays down. Both halves of a lethal pair therefore gate
the same warning, which is why tier 2 exists and is four times tier 1.

Tier 4 -- the 143 species with no dangerous neighbour at all -- is NOT in
the pack. An error there cannot change a hazard line, because rule 1
renders nothing for a species with no recorded toxicity: the worst case is
a wrong name on a harmless mushroom.

**The merge step is not optional, and the reason is a data-loss hazard.**
`character_states.py import` is authoritative: it wipes any state not
present in the sheet it is given. Feeding a 629-row pack to it would
silently delete the 734 rows that were left out. `--merge` reads the
returned pack, writes only the rows it covers back into the full
worksheet, and leaves every other row exactly as it was.
"""
from __future__ import annotations

import csv
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
TAXONOMY = ROOT / "data" / "taxonomy.seed.json"
WORKSHEET = ROOT / "docs" / "character-states-worksheet.csv"
PACK = ROOT / "docs" / "review-pack.csv"

DANGER = {"DEADLY", "SERIOUS"}

#: canonical column -> the heading a reviewer sees in the .xlsx.
#: Written and read through this one map, so renaming a heading for
#: legibility cannot break the merge. Anything absent keeps its own name.
LABELS: dict[str, str] = {
    "PRIORITY": "Priority",
    "WHY": "Why it is in the pack",
    "scientific_name": "Species",
    "common_name": "Common name",
    "toxicity": "Hazard",
    "character_label": "Character",
    "question": "The question a user is asked",
    "permitted_states": "Answer options available",
    "RECORDED_states": "Currently recorded",
    "AGREE": "Agree? (Y/N)",
    "CORRECTED_states": "Corrected states",
    "REVIEW_notes": "Notes",
}

#: The order a reviewer reads them in, with column widths and which wrap.
#: The two machine keys go last: they are what `--merge` matches on and
#: nobody should be editing them.
SHEET = [
    ("PRIORITY", 9, False), ("scientific_name", 24, False),
    ("common_name", 20, False), ("toxicity", 13, False),
    ("character_label", 20, False), ("question", 42, True),
    ("permitted_states", 40, True), ("RECORDED_states", 28, True),
    ("AGREE", 12, False), ("CORRECTED_states", 28, True),
    ("REVIEW_notes", 40, True), ("REVIEWER", 16, False),
    ("REVIEW_DATE", 13, False), ("WHY", 34, True),
    ("species_key", 26, False), ("character", 18, False),
]

#: Columns the reviewer types into, tinted so they read as "yours".
ENTRY = {"AGREE", "CORRECTED_states", "REVIEW_notes", "REVIEWER", "REVIEW_DATE"}


def _canonical(heading: str) -> str:
    """A heading from a returned sheet, as the canonical column name.

    Accepts the machine name, the reviewer-facing label, and a heading
    somebody has re-typed with different case or spacing -- a returned
    spreadsheet has been through Excel and a human, and refusing it over
    a capital letter would send the work back for no reason.

    **The order matters, because two headings collide.** The machine
    column `character` and the label `Character`, which belongs to
    `character_label`, are the same word in different case. Matching
    labels first sent the merge key to the wrong column and every
    correction landed on nothing -- found by the round-trip test rather
    than by a reviewer's lost afternoon. An exact machine name therefore
    wins outright, and only then is a label matched loosely."""
    seen = " ".join((heading or "").split())
    if seen in COLUMNS:
        return seen
    folded = seen.casefold()
    for key, label in LABELS.items():
        if folded == label.casefold():
            return key
    for key in COLUMNS:
        if folded == key.casefold():
            return key
    return seen


def _read_returned(path: pathlib.Path) -> list[dict[str, str]]:
    """The returned pack as rows keyed by canonical column name.

    `.xlsx` because that is what gets sent and therefore what comes back;
    `.csv` because that is what the merge took before and somebody may
    still have one."""
    if path.suffix.lower() in (".xlsx", ".xlsm"):
        try:
            from openpyxl import load_workbook
        except ImportError:
            print("REFUSING: reading a spreadsheet needs openpyxl.\n"
                  "  pip install openpyxl\n"
                  "  ...or open the file in Excel and Save As CSV.",
                  file=sys.stderr)
            raise SystemExit(1)
        book = load_workbook(path, read_only=True, data_only=True)
        sheet = book["Review"] if "Review" in book.sheetnames else book.worksheets[0]
        rows = sheet.iter_rows(values_only=True)
        header = [_canonical(str(c) if c is not None else "") for c in next(rows)]
        out = [
            {h: ("" if v is None else str(v)) for h, v in zip(header, values)}
            for values in rows
        ]
        book.close()
        return out
    with path.open(encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        reader.fieldnames = [_canonical(h) for h in (reader.fieldnames or [])]
        return list(reader)

COLUMNS = [
    "PRIORITY", "WHY",
    "scientific_name", "common_name", "toxicity",
    "character_label", "question", "permitted_states",
    "RECORDED_states",
    "AGREE", "CORRECTED_states", "REVIEW_notes", "REVIEWER", "REVIEW_DATE",
    "species_key", "character",          # keys, last: needed by --merge, not by a reader
]


def tiers() -> dict[str, tuple[int, str]]:
    """species key -> (tier, why), for the species that gate a warning."""
    species = {s["key"]: s for s in json.loads(TAXONOMY.read_text())["species"]}
    deadly = {k for k, s in species.items() if s["toxicity"] == "DEADLY"}
    serious = {k for k, s in species.items() if s["toxicity"] == "SERIOUS"}

    facing: dict[str, set[str]] = {"DEADLY": set(), "SERIOUS": set()}
    for key, sp in species.items():
        for other in sp.get("lookalikes") or []:
            if other not in species:
                continue
            for a, b in ((key, other), (other, key)):
                if a in deadly:
                    facing["DEADLY"].add(b)
                elif a in serious:
                    facing["SERIOUS"].add(b)

    out: dict[str, tuple[int, str]] = {}
    for key in deadly | serious:
        out[key] = (1, "can kill or cause serious harm")
    for key in facing["DEADLY"] - deadly - serious:
        out[key] = (2, "confused in the field with a species that can kill")
    for key in facing["SERIOUS"] - deadly - serious - set(out):
        out[key] = (3, "confused with a species that causes serious harm")
    return out


def emit() -> int:
    priority = tiers()
    rows = list(csv.DictReader(WORKSHEET.open(encoding="utf-8")))
    kept = []
    for row in rows:
        if row["species_key"] not in priority:
            continue
        tier, why = priority[row["species_key"]]
        kept.append({
            "PRIORITY": tier,
            "WHY": why,
            "scientific_name": row["scientific_name"],
            "common_name": row["common_name"],
            "toxicity": row["toxicity"],
            "character_label": row["character_label"],
            "question": row["question"],
            "permitted_states": row["permitted_states"],
            "RECORDED_states": row["REVIEW_states"],
            "AGREE": "",
            "CORRECTED_states": "",
            "REVIEW_notes": "",
            "REVIEWER": "",
            "REVIEW_DATE": "",
            "species_key": row["species_key"],
            "character": row["character"],
        })

    # Deadliest first inside each tier, then species, then character, so the
    # sheet can be worked top to bottom and abandoned anywhere.
    order = {"DEADLY": 0, "SERIOUS": 1, "TOXIC": 2, "NO_RECORDED_TOXICITY": 3}
    kept.sort(key=lambda r: (r["PRIORITY"], order[r["toxicity"]],
                             r["scientific_name"], r["character_label"]))

    with PACK.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(kept)

    for tier in (1, 2, 3):
        rs = [r for r in kept if r["PRIORITY"] == tier]
        print(f"  tier {tier}: {len({r['species_key'] for r in rs}):>4} species "
              f"{len(rs):>5} rows   {rs[0]['WHY'] if rs else ''}")
    print(f"\n{PACK.relative_to(ROOT)}  --  {len(kept)} rows of {len(rows)}, "
          f"{len({r['species_key'] for r in kept})} species of "
          f"{len({r['species_key'] for r in rows})}")
    return 0


READ_ME = [
    ("Funga \u2014 field character review", "title"),
    ("", ""),
    ("{n} rows over {sp} species. Each row is one species and one character: which", ""),
    ("states that species can actually show. The app uses it to decide what a", ""),
    ("user's answer rules out.", ""),
    ("", ""),
    ("The first {t1} rows \u2014 priority 1, the species that can kill or cause serious", "b"),
    ("harm \u2014 would be enough to launch. Everything after that improves the app", "b"),
    ("rather than unblocking it.", "b"),
    ("", ""),
    ("How to fill it in", "h"),
    ("\u2022  Put Y or N in the Agree column. A row left blank is treated as untouched.", ""),
    ("\u2022  If you disagree, put the right states in Corrected states, semicolon separated.", ""),
    ("\u2022  A correction has to be one of the Answer options listed in that row. If the", ""),
    ("    option you need is missing, say so in Notes and it will be added properly.", ""),
    ("\u2022  If you are unsure, leave the row blank. Blank means \u201cnot described\u201d, which the", ""),
    ("    app treats as no evidence at all, and that is always safe.", ""),
    ("\u2022  A row you look at and decide should stay EMPTY has been reviewed. Say so in Notes.", ""),
    ("", ""),
    ("One thing that looks wrong and is not", "h"),
    ("The lists are deliberately asymmetric. For a dangerous species they are generous,", ""),
    ("because leaving off a state it can show would let a correct observation falsely", ""),
    ("dismiss something lethal. For its harmless lookalike they are tight, because", ""),
    ("contradicting the harmless one pushes probability back toward the lethal one.", ""),
    ("", ""),
    ("Please return the file rather than a written list \u2014 it merges back row by row.", "b"),
    ("", ""),
    ("Generated {date} from data/taxonomy.seed.json. None of it has been", "small"),
    ("checked by a mycologist, which is the whole of the release blocker.", "small"),
]


def xlsx(out: pathlib.Path | None = None) -> int:
    """Write the pack as the spreadsheet a reviewer is actually sent."""
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
        from openpyxl.utils import get_column_letter
        from openpyxl.worksheet.datavalidation import DataValidation
    except ImportError:
        print("REFUSING: writing the spreadsheet needs openpyxl.\n"
              "  pip install openpyxl", file=sys.stderr)
        return 1

    import datetime

    if not PACK.exists():
        print(f"REFUSING: no {PACK.name}. Run --emit first.", file=sys.stderr)
        return 1
    rows = list(csv.DictReader(PACK.open(encoding="utf-8")))
    out = out or PACK.with_suffix(".xlsx")

    INK, MOSS = "1B1F17", "3A5230"
    head = PatternFill("solid", fgColor="E8EDE2")
    deadly = PatternFill("solid", fgColor="F7DCDA")
    serious = PatternFill("solid", fgColor="FBEBD2")
    entry = PatternFill("solid", fgColor="FFFDF0")
    edge = Side(style="thin", color="D7DED0")
    box = Border(left=edge, right=edge, top=edge, bottom=edge)

    book = Workbook()
    rm = book.active
    rm.title = "Read me"
    rm.column_dimensions["A"].width = 100
    fill_in = {
        "n": f"{len(rows):,}",
        "sp": len({r["species_key"] for r in rows}),
        "t1": sum(1 for r in rows if r["PRIORITY"] == "1"),
        "date": f"{datetime.date.today():%d %B %Y}",
    }
    for i, (text, kind) in enumerate(READ_ME, start=1):
        cell = rm.cell(row=i, column=1, value=text.format(**fill_in))
        cell.font = {
            "title": Font(name="Calibri", size=16, bold=True, color=INK),
            "h": Font(name="Calibri", size=12, bold=True, color=MOSS),
            "b": Font(name="Calibri", size=11, bold=True, color=INK),
            "small": Font(name="Calibri", size=9, color="6B7360"),
        }.get(kind, Font(name="Calibri", size=11, color=INK))

    ws = book.create_sheet("Review")
    for j, (key, width, wrap) in enumerate(SHEET, start=1):
        cell = ws.cell(row=1, column=j, value=LABELS.get(key, key))
        cell.font = Font(name="Calibri", size=10, bold=True, color=INK)
        cell.fill = head
        cell.alignment = Alignment(vertical="center", wrap_text=True)
        cell.border = box
        ws.column_dimensions[get_column_letter(j)].width = width
    ws.row_dimensions[1].height = 30

    for i, row in enumerate(rows, start=2):
        for j, (key, width, wrap) in enumerate(SHEET, start=1):
            cell = ws.cell(row=i, column=j, value=row.get(key, ""))
            cell.font = Font(name="Calibri", size=10, color=INK)
            cell.alignment = Alignment(vertical="top", wrap_text=wrap)
            cell.border = box
            if key == "toxicity" and row["toxicity"] in DANGER:
                cell.fill = deadly if row["toxicity"] == "DEADLY" else serious
                cell.font = Font(name="Calibri", size=10, bold=True,
                                 color="8D2B24" if row["toxicity"] == "DEADLY" else "8A5A12")
            elif key in ENTRY:
                cell.fill = entry

    agree_col = get_column_letter(1 + [k for k, _, _ in SHEET].index("AGREE"))
    yn = DataValidation(type="list", formula1='"Y,N"', allow_blank=True, showDropDown=False)
    yn.promptTitle, yn.prompt = "Agree?", "Y if the recorded states are right, N if not"
    ws.add_data_validation(yn)
    yn.add(f"{agree_col}2:{agree_col}{len(rows) + 1}")

    # Four columns frozen, so the species stays in view while reading right.
    ws.freeze_panes = "E2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(SHEET))}{len(rows) + 1}"

    book.save(out)
    print(f"  {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}"
          f"  {len(rows)} rows, {fill_in['t1']} of them priority 1")
    return 0


def merge(returned: pathlib.Path) -> int:
    """Write a returned pack back WITHOUT touching anything it omits."""
    if not returned.exists():
        print(f"REFUSING: no such file {returned}", file=sys.stderr)
        return 1

    given = {}
    for row in _read_returned(returned):
        if not row.get("species_key") or not row.get("character"):
            continue                       # a blank row off the end of the sheet
        agree = (row.get("AGREE") or "").strip().lower()
        corrected = (row.get("CORRECTED_states") or "").strip()
        if not agree and not corrected:
            continue                       # untouched: leave the row alone
        given[(row["species_key"], row["character"])] = (agree, corrected, row)

    rows = list(csv.DictReader(WORKSHEET.open(encoding="utf-8")))
    header = list(rows[0])
    changed = disagreed = 0
    # A correction that is not one of the character's own options would sit
    # in the worksheet looking fine and be refused later by
    # `character_states.py import`. Say so here, where the returned sheet is
    # still in front of whoever is merging it, rather than two steps on.
    suspect: list[str] = []
    for row in rows:
        hit = given.get((row["species_key"], row["character"]))
        if not hit:
            continue
        agree, corrected, source = hit
        if corrected and agree not in ("y", "yes"):
            allowed = set(row["permitted_states"].split(";"))
            unknown = [v for v in corrected.split(";") if v.strip() not in allowed]
            if unknown:
                suspect.append(
                    f"{row['scientific_name']} / {row['character_label']}: "
                    f"{unknown} not an option for this character"
                )
            row["REVIEW_states"] = corrected
            disagreed += 1
        row["REVIEW_notes"] = source.get("REVIEW_notes") or row["REVIEW_notes"]
        row["REVIEWER"] = source.get("REVIEWER") or row["REVIEWER"]
        row["REVIEW_DATE"] = source.get("REVIEW_DATE") or row["REVIEW_DATE"]
        changed += 1

    with WORKSHEET.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=header)
        writer.writeheader()
        writer.writerows(rows)

    print(f"  {changed} rows carried back, {disagreed} of them corrected")
    for line in suspect:
        print(f"  CHECK: {line}")
    print(f"  {len(rows) - changed} rows untouched -- the pack is a SLICE, and "
          f"`character_states.py import` would have wiped them")
    print(f"\nNext: python scripts/character_states.py import")
    return 0


def main() -> int:
    if len(sys.argv) >= 2 and sys.argv[1] == "--emit":
        return emit()
    if len(sys.argv) >= 2 and sys.argv[1] == "--xlsx":
        return xlsx(pathlib.Path(sys.argv[2]) if len(sys.argv) == 3 else None)
    if len(sys.argv) == 3 and sys.argv[1] == "--merge":
        return merge(pathlib.Path(sys.argv[2]))
    print(__doc__.strip().splitlines()[0], file=sys.stderr)
    print("\n  python scripts/review_pack.py --emit"
          "\n  python scripts/review_pack.py --xlsx"
          "\n  python scripts/review_pack.py --merge <returned.csv|.xlsx>", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
