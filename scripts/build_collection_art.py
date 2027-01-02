#!/usr/bin/env python3
"""The Fungarium's two pieces of art, and a wall to look at them on.

    python scripts/build_collection_art.py

Writes `docs/design/collection/unseen.svg` and `docs/design/collection/
wall.html`. NOTHING here is wired into the app: `app/src/lib/collection.ts`
is not imported by any screen, the Fungarium is parked until after launch,
and these outputs live under `docs/design/` rather than `app/assets/` so a
build cannot pick them up by accident.

**There is no second mushroom drawing.** The unseen silhouette imports CAP
and STEM_OPEN from `docs/logo/mark.py` and re-inks them. Drawing another
mushroom is the fault this project keeps meeting -- the ebook's field data,
the walkthrough's palette, the `named` count -- two hand-kept copies of one
thing, drifting silently. Here the drift would show as a slightly different
mushroom on the two surfaces a user looks at most.

The colours are read out of `theme.ts` for the same reason, with
`theme_colours` borrowed from `build_walkthrough_page.py`.

## Why an illustration was not commissioned

The obvious way to fill a card wall is 271 species illustrations. It is the
wrong way here and the reason is the project's own.

**An illustration is a mycological claim that nothing can scan.** The Learn
posts are a typed module in the repo precisely so `content.test.ts` can run
rule 1 over every word of them; a website was rejected because species
claims would then live somewhere no diff reaches. A drawing is further out
still -- no test can see that the ring is drawn too low, the volva is
missing, or the gills are free where the species has them adnate. With
`taxonomy_reviewed: false` still the release blocker, 271 drawings are 271
new unreviewed claims, on the surface `collection.ts` itself calls the one
people screenshot.

And the lethal pairs make it unanswerable rather than merely expensive.
*Amanita phalloides* against *A. virosa*, the two ivory funnels, the
*geophylla* complex that was folded back together in October because the
white and lilac forms **cannot be separated visually**. A drawing that
makes such a pair look different is a lie; one that makes them look the
same is useless on a card. There is no correct illustration to commission.

**So the card art is the user's own photograph** -- Martin's call,
2027-01-02. It makes no claim the app has not already made, needs no
review, carries no licence, and improves at `found-again`, where two finds
mean two photographs. That leaves exactly one drawing to make: the
placeholder for a species the user has not found, which is this file.

## What the unseen card may not do

Two things, both load-bearing, both visible in the wall this writes.

**It does not name the species.** 271 named-but-unfound cards is a
checklist of things to go and find, and ten of those entries can kill you.
That is the `collection.ts` argument about "6 of 271 found" carried onto
the wall itself: a completion score against a species list is the wrong
shape here. An unseen card is a silhouette and nothing else, and the wall
is built from what the user HAS found plus a quiet remainder.

**It carries no hazard line either**, because there is nothing to attach
one to. A hazard belongs to an identification; rule 1 renders `DEADLY`,
`SERIOUS` and `TOXIC` on a species the app has named, and never renders
`NO_RECORDED_TOXICITY` at all. A found card shows its hazard exactly as the
result screen does.
"""

from __future__ import annotations

import base64
import io
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "docs" / "logo"))

from mark import CAP, DY, STEM_OPEN  # noqa: E402

OUT = ROOT / "docs" / "design" / "collection"
THEME = ROOT / "app" / "src" / "lib" / "theme.ts"


def theme_colours() -> dict[str, str]:
    """Read `colour` out of theme.ts.

    Lifted from `build_walkthrough_page.py`, brace counter and all: a flat
    regex mixes `colour` with the other `name: 'value'` objects in the file.
    """
    src = THEME.read_text(encoding="utf-8")
    start = src.index("colour: {") + len("colour: {")
    depth, end = 1, start
    while depth:
        depth += (src[end] == "{") - (src[end] == "}")
        end += 1
    return dict(re.findall(r"^\s*(\w+): '([^']+)',", src[start:end - 1], re.M))


def silhouette(ink: str, stroke: int = 30) -> str:
    """The mark's own geometry, re-inked and with no ground.

    `mark()` itself is not called because it always emits a 512 square with
    its own width and height; a card wants the paths at whatever size the
    box is. The geometry is imported, never restated -- change the mushroom
    in `mark.py` and this follows.
    """
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">'
        f'<g fill="{ink}" stroke="{ink}" stroke-width="{stroke}" '
        'stroke-linejoin="round" stroke-linecap="round" '
        f'transform="translate(0,{DY})">'
        f'<path d="{CAP}"/>'
        f'<path d="{STEM_OPEN}" stroke-linecap="butt"/>'
        "</g></svg>"
    )


# Stand-in photographs. These are Martin's own Learn card frames, which are
# committed and EXIF-stripped; the species beside each one is arbitrary and
# the page says so in its own words. A preview that silently paired a name
# with a photograph would be making exactly the field-guide claim this file
# spends its docstring refusing to make.
STANDINS = ["home", "answers-that-mislead-me", "photographing-a-mushroom",
            "spore-prints", "why-i-refuse", "what-the-percentages-mean"]

# One card per tier above `unseen`, plus a DEADLY one, because the hazard
# line is the part of the design that has to be got right rather than the
# part that is pretty. Toxicity is read from the taxonomy, never typed here.
FOUND = [
    ("Mycena galericulata", "found-again", "home"),
    ("Amanita muscaria", "resolved", "photographing-a-mushroom"),
    ("Amanita phalloides", "seen", "why-i-refuse"),
    ("Hygrocybe coccinea", "evidenced", "spore-prints"),
    ("Coprinopsis atramentaria", "seen", "answers-that-mislead-me"),
    ("Sarcoscypha austriaca", "seen", "what-the-percentages-mean"),
]

TIER_LABEL = {
    "seen": "Photographed",
    "evidenced": "Evidence given",
    "resolved": "Refusal lifted",
    "found-again": "Found twice",
}

# Rule 1. `NO_RECORDED_TOXICITY` is absent rather than empty, exactly as
# `hazardLabel` and the walkthrough's HAZARD map have no entry for it: a
# species the app has nothing to say about shows a name and nothing else.
HAZARD = {
    "DEADLY": "Can kill",
    "SERIOUS": "Serious poisoning on record",
    "TOXIC": "Toxic",
}


def taxonomy() -> dict[str, dict]:
    import json
    species = json.loads(
        (ROOT / "data" / "taxonomy.seed.json").read_text(encoding="utf-8")
    )["species"]
    return {s["scientific_name"]: s for s in species}


# The card draws a photograph at 124pt tall. Inlining the 780x390 Learn
# asset serves three times the pixels the page ever shows, six times over,
# and the page is one self-contained file meant to be sent to somebody.
CARD_PX = (370, 248)  # 2x the 185x124 the grid measures at 430pt


def data_uri(path: pathlib.Path) -> str:
    """Inline a photograph, cut to what the card draws.

    Written through a fresh `Image` with no `exif=` argument, which is the
    only reliable strip -- Pillow carries a source's EXIF through a resize,
    and the reason `build_learn_images.py` does the same is that these are
    Martin's own frames and a photograph carries location. The sources here
    are already stripped; doing it again costs nothing and means this path
    cannot be caught out by whatever is dropped in next.
    """
    from PIL import Image

    src = Image.open(path)
    src.load()
    w, h = CARD_PX
    scale = max(w / src.width, h / src.height)
    box = src.resize((round(src.width * scale), round(src.height * scale)),
                     Image.LANCZOS)
    left = (box.width - w) // 2
    top = (box.height - h) // 2
    out = Image.new("RGB", (w, h))
    out.paste(box.crop((left, top, left + w, top + h)))

    buf = io.BytesIO()
    out.save(buf, "JPEG", quality=78, optimize=True, progressive=True)
    return ("data:image/jpeg;base64,"
            + base64.b64encode(buf.getvalue()).decode("ascii"))


def card(name: str, tier: str, photo: str, tax: dict[str, dict],
         c: dict[str, str]) -> str:
    """One found card: photograph, name, what the user established, hazard."""
    species = tax[name]
    common = (species.get("common_names") or [None])[0]
    hazard = HAZARD.get(species["toxicity"])
    img = data_uri(ROOT / "app" / "assets" / "learn" / f"{photo}.jpg")
    hazard_html = (
        f'<p class="hazard">{hazard}</p>' if hazard else ""
    )
    return f"""      <figure class="card">
        <img class="shot" src="{img}" alt="">
        <figcaption>
          <p class="common">{common or name}</p>
          <p class="latin">{name}</p>
          {hazard_html}
          <p class="tier">{TIER_LABEL[tier]}</p>
        </figcaption>
      </figure>"""


# Two columns at the phone widths this app is designed against; the card
# carries a name, a hazard and a tier, which three to a row cannot hold.
COLUMNS = 2


def empty_slots(found: int, columns: int = COLUMNS) -> int:
    """How many placeholder cards to draw. NOT the size of the remainder.

    Drawn as a grid of 271 this wall would be 265 empty boxes behind six
    real ones -- and a wall that shows the remainder is counting it,
    whatever the caption underneath says. That is the `collection.ts`
    objection to "6 of 271 found" arriving as a picture instead of a
    number, and the first version of this page had it: eight placeholders
    took more of the page than the six finds, which is what looking at the
    render showed and what no amount of reading the code would have.

    So placeholders exist to stop a sparse grid reading as a broken one,
    and for nothing else: enough to finish the current row, plus one row.
    Six finds gets two; one find gets three. The count never grows with the
    label space, which is the property that matters -- it is the same wall
    at 271 species as at 2,000.
    """
    return (-found % columns) + columns


def unseen_card(svg: str) -> str:
    """A slot the user has not filled.

    No name, no hazard, no number. See the docstring: a wall of named
    unfound species is a list of things to go and find, and ten of them can
    kill you.
    """
    uri = "data:image/svg+xml;base64," + base64.b64encode(
        svg.encode("utf-8")).decode("ascii")
    return ('      <figure class="card unseen">'
            f'<img class="shot" src="{uri}" alt="Not yet found">'
            '<figcaption></figcaption></figure>')


def page(c: dict[str, str], tax: dict[str, dict], svg: str) -> str:
    found = "\n".join(card(n, t, p, tax, c) for n, t, p in FOUND)
    unseen = "\n".join(unseen_card(svg)
                       for _ in range(empty_slots(len(FOUND))))
    return f"""<!DOCTYPE html>
<html lang="en-GB"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Funga — the card wall, in draft</title>
<style>
  :root {{
    --surface: {c['surface']}; --raised: {c['surfaceRaised']};
    --border: {c['border']}; --text: {c['text']};
    --muted: {c['textMuted']}; --faint: {c['textFaint']};
    --danger: {c['danger']}; --danger-surface: {c['dangerSurface']};
    --accent: {c['accent']}; --on-accent: {c['onAccent']};
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; background: var(--raised); color: var(--text);
    font: 16px/1.5 -apple-system, "Segoe UI", system-ui, sans-serif; }}
  .sheet {{ max-width: 430px; margin: 0 auto; background: var(--surface);
    min-height: 100vh; padding: 24px; }}
  .warn {{ background: var(--danger-surface); border: 1px solid var(--danger);
    border-radius: 10px; padding: 12px 14px; margin: 0 0 24px;
    font-size: 13px; line-height: 1.45; color: var(--text); }}
  .warn b {{ color: var(--danger); }}
  h1 {{ font: 600 22px/1.25 Georgia, "Times New Roman", serif; margin: 0 0 4px; }}
  .standfirst {{ margin: 0 0 24px; color: var(--muted); font-size: 14px; }}
  h2 {{ font-size: 13px; text-transform: uppercase; letter-spacing: .08em;
    color: var(--faint); margin: 28px 0 10px; font-weight: 600; }}
  .grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }}
  .card {{ margin: 0; border: 1px solid var(--border); border-radius: 12px;
    overflow: hidden; background: var(--surface); }}
  .shot {{ display: block; width: 100%; height: 124px; object-fit: cover; }}
  figcaption {{ padding: 10px 11px 12px; }}
  .common {{ margin: 0; font-size: 14px; font-weight: 600; line-height: 1.25; }}
  .latin {{ margin: 2px 0 0; font-size: 12px; font-style: italic;
    color: var(--muted); }}
  .hazard {{ margin: 7px 0 0; font-size: 12px; font-weight: 700;
    color: var(--danger); }}
  .tier {{ margin: 7px 0 0; font-size: 12px; color: var(--faint); }}
  .unseen {{ background: var(--raised); border-style: dashed; }}
  .unseen .shot {{ background: var(--raised); object-fit: contain;
    padding: 26px; height: 124px; }}
  .unseen figcaption {{ padding: 10px 11px 12px; min-height: 40px; }}
  .remainder {{ margin: 14px 0 0; color: var(--faint); font-size: 13px; }}
  footer {{ margin: 32px 0 0; padding-top: 16px;
    border-top: 1px solid var(--border); color: var(--faint); font-size: 12px; }}
</style></head>
<body><div class="sheet">

  <p class="warn"><b>Draft layout, not a real collection.</b> The
  photographs are Martin's own, standing in. <b>The species beside each one
  is arbitrary and is not an identification of that photograph.</b> Nothing
  here is wired into the app; the Fungarium is parked until after launch.</p>

  <h1>Your Fungarium</h1>
  <p class="standfirst">What you have established, by species. The log
  beside it is the same finds in the order they happened.</p>

  <h2>Found</h2>
  <div class="grid">
{found}
{unseen}
  </div>
  <p class="remainder">Room for the next one. The species you have not
  found are not listed here and are not counted &mdash; this is what you
  have established, not how much of a list is left.</p>

  <footer>The card art is the photograph you took. A species you have not
  found shows the mark and no name &mdash; naming them would make this a
  checklist, and ten of the species in here can kill you.</footer>

</div></body></html>
"""


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    c = theme_colours()
    tax = taxonomy()

    svg = silhouette(c["border"])
    (OUT / "unseen.svg").write_text(svg, encoding="utf-8")

    html = page(c, tax, svg)
    (OUT / "wall.html").write_text(html, encoding="utf-8")

    print(f"  unseen.svg   {len(svg):,} bytes, ink {c['border']} "
          f"from theme.ts")
    print(f"  wall.html    {len(html):,} bytes, {len(FOUND)} found cards, "
          "photographs inlined")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
