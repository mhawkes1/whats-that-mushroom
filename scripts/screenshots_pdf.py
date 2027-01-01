"""Bind `docs/screenshots/` into one PDF, for somebody who wants the set.

    node scripts/screenshots.js      # the screens themselves
    python scripts/icon_sheet.py     # and the logo, from app/assets/
    python scripts/screenshots_pdf.py

One screen per page, scaled to fit with a margin, in the order a person
meets them rather than the order they are named: the front page first and
the emergency screen last, because that is the one you hope nobody reads.

It was `whats-that-mushroom-screens.pdf` until 2026-11-08, which is the
book's title rather than the app's -- the app has been Funga since
2026-10-27. Nothing referenced the old file, which is the only reason
renaming it was free.
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SHOTS = ROOT / "docs" / "screenshots"
OUT = SHOTS / "funga-screens.pdf"

# A4 at 150 dpi.
PAGE = (1240, 1754)
MARGIN = 60

ORDER = [
    # The logo first, because the set did not contain it until 2026-11-08.
    # The masthead shows the mark as a cream silhouette on a photograph with
    # no ground under it, which is not the logo -- the logo is cream on a
    # moss plate. `scripts/icon_sheet.py` composes it from `app/assets/`.
    "00-app-icon",
    "03-front-page",
    "02-consent-every-box-on-its-own",
    "04-learn",
    # Every post, not a representative one. Five is the whole section.
    "04b-post-why-i-refuse",
    "04c-post-what-the-percentages-mean",
    "04d-post-photographing-a-mushroom",
    "04e-post-spore-prints",
    "04f-post-answers-that-mislead-me",
    "01-observe",
    "05-field-notes",
    "07-result",
    "08-result-after-answering",
    # The same screen with the save refused. A real state, provoked by
    # filling every slot until the log exceeds the browser's storage.
    "07b-result-not-saved",
    "09-history",
    # All three phases of the flow that asks a user for twelve hours.
    "sp-01-making-a-print",
    "sp-02-developing",
    "sp-03-reading-the-colour",
    "10-emergency",
]


def main() -> int:
    # Both directions. The one-way check refused a missing page and said
    # nothing about a page nobody listed, so `01-observe` was captured on
    # 2027-01-01 and left out of the PDF for a day without a murmur -- the
    # project's own "a list is not a check", in the script written to bind
    # the list together. A new screenshot now has to be placed deliberately.
    have = {f.stem for f in SHOTS.glob("*.png")}
    unlisted = sorted(have - set(ORDER))
    if unlisted:
        raise SystemExit(
            "  REFUSING: " + ", ".join(unlisted) + " is not in ORDER.\n"
            "  Put it where it belongs in the sequence, or delete it. A page\n"
            "  that exists and is not bound is one nobody will notice is gone."
        )

    missing = [n for n in ORDER if not (SHOTS / f"{n}.png").exists()]
    if missing:
        raise SystemExit(
            "  REFUSING: no screenshot for " + ", ".join(missing)
            + "\n  Run `node scripts/screenshots.js` first; it drives the real"
              " client,\n  and `python scripts/icon_sheet.py` for the logo page."
              "\n  These are output, not files kept by hand."
        )

    pages = []
    for name in ORDER:
        shot = Image.open(SHOTS / f"{name}.png").convert("RGB")
        page = Image.new("RGB", PAGE, "white")
        scale = min((PAGE[0] - 2 * MARGIN) / shot.width,
                    (PAGE[1] - 2 * MARGIN) / shot.height)
        fitted = shot.resize(
            (int(shot.width * scale), int(shot.height * scale)), Image.LANCZOS
        )
        page.paste(fitted, ((PAGE[0] - fitted.width) // 2,
                            (PAGE[1] - fitted.height) // 2))
        pages.append(page)

    pages[0].save(OUT, save_all=True, append_images=pages[1:], resolution=150.0)
    print(f"  {OUT.relative_to(ROOT)}  {len(pages)} pages, "
          f"{OUT.stat().st_size / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
