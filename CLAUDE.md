# What's That Mushroom — working notes

Fungi identification that reports honest uncertainty. Read `docs/SAFETY.md`
before changing anything in `server/app/safety.py` or `data/taxonomy.seed.json`.

## What this project is

A mushroom identification app whose competitive advantage is **admitting when
it doesn't know**. It competes with PictureMushroom-class consumer apps, which
independent evaluations put at around coin-flip species accuracy and which
always answer because their business model requires confidence.

It deliberately does **not** compete with iNaturalist on community scale,
accuracy or taxonomic breadth. See `docs/POSITIONING.md`.

## Rules that must not be broken

These are product requirements, not style preferences. Each is enforced by a
test; if a change makes a test here fail, the change is wrong.

1. **Never make an edibility claim, in either direction.** No "edible",
   "safe to eat", "choice" — and equally no "inedible" or "not assessed as
   safe". This identifies mushrooms; it does not rule on meals. `toxicity`
   records a *hazard*: `DEADLY`, `SERIOUS` and `TOXIC` are shown, because a
   hazard the app conceals is worse than one it names, and
   `NO_RECORDED_TOXICITY` is **never rendered** — that species shows a name
   and nothing else.
2. **Never resolve a lethal ambiguity from a photograph.** If top candidates
   straddle a known dangerous pair, return `dangerous_group` and name neither.
3. **Never round away a small probability of death.** 2% on a deadly species
   triggers the full warning.
4. **Never show uncalibrated confidence as confidence.** If calibration has
   not been fitted, say so.
5. **Never ask for a taste test while a deadly candidate holds mass.**
   Amatoxins are tasteless.
6. **Never select checkpoints on accuracy.** Selection is on risk-weighted
   error.

## Current status

**The model exists.** Five training runs; `server/app/config.py` serves
`ml/runs/run5` -- 271 species, 83.3% top-1, and the first run ever to
measure **zero silent dangerous confusions**, on its test split and again
on its validation split. Installing it is a three-file copy and nothing
else; see the run five section at the end of this file for what the
numbers do and do not support.

`model.onnx` is NOT in the repository and never will be (350 MB). So a
fresh clone -- cloud session, CI, a new laptop -- serves the **stub
backend** and `/health` reports `model_loaded: false`, which is correct
rather than broken. Do not read a stub verdict as a model failure, and do
not read the three-file copy as optional: *this* checkout has no model.

**648 tests pass**: 473 Python (`python -m pytest ml/tests server/tests -q`,
plus 1 skipped) and 175 client (`cd app && npm test`). The figure was
written once as 210 and left for two months while the suite tripled; count
it, do not quote it.

**What is still false in `/health`:** `calibrated` follows the model, so it
is false wherever the model is; `taxonomy_reviewed` is false everywhere and
is the one that blocks release.

The training pipeline has been rehearsed end to end on synthetic data
(`python scripts/smoke_e2e.py`, ~1 minute on CPU, no dataset or network
needed). Run it before paying for GPU time and after any change to the model,
the config schema or the export path.

**Blocking for any public release: the taxonomy has not been reviewed by a
qualified mycologist.** Toxicity data, lookalike relationships and diagnostic
characters come from standard references but are unverified.

## Layout

| Path | What it holds |
| --- | --- |
| `data/taxonomy.seed.json` | 271 UK species, lookalike graph, toxicity, diagnostic characters, character states |
| `ml/fungi_ml/taxonomy.py` | Species model and the asymmetric risk matrix |
| `ml/fungi_ml/losses.py` | Risk-weighted objective |
| `ml/fungi_ml/calibrate.py` | Temperature scaling, threshold fitting |
| `ml/fungi_ml/evaluate.py` | Safety-first metrics, model card generation |
| `server/app/safety.py` | The safety layer — read first |
| `server/app/interrogation.py` | Question selection; gain computed in `evidence.py` |
| `server/app/evidence.py` | Answer likelihoods, the safety floors, expected gain |
| `server/app/ood.py` | Free-energy check for "that isn't something I know" |
| `server/app/spore_print.py` | Reads a photographed spore print against a colour chart |
| `server/app/characters.py` | How to ask a non-expert for evidence |
| `app/` | Expo React Native client |
| `app/src/lib/observationLog.ts` | Local history; what a stored verdict may say later |
| `app/src/components/AppHeader.tsx` | Front-page header; `APP_NAME` lives here |
| `app/src/content/posts.ts` | The Learn posts, bundled; what a post may and may not claim |
| `scripts/build_learn_images.py` | Ingests and derives the Learn card photographs; applies EXIF orientation, then strips |
| `scripts/review_pack.py` | The slice of the character table a mycologist must check before launch, and the safe way back |
| `docs/review-pack.csv` | 629 rows over 128 species, deadliest first; tiers 1-3 of 4 |
| `server/app/disclaimer.py` | What a user acknowledges before first use; the version is the text |
| `server/app/incidents.py` | Reports that the app was wrong, and how they are graded |
| `docs/INCIDENTS.md` | Who acts on a report, and in what order |
| `scripts/build_ebook.py` | Fills the companion ebook's field slots from the taxonomy |
| `scripts/demo.py` | Drives the real safety layer, engine and matcher in a terminal |
| `scripts/frdbi_gap.py` | Label space vs. how often things are actually found |
| `scripts/species_list.py` | Generates `docs/SPECIES.md`, the label space for a human to read |
| `scripts/evidence_audit.py` | Where evidence about a dangerous species works only one way |
| `docs/evidence-audit.csv` | Its 795 findings, worst first |
| `docs/frdbi-top-250.csv` | The 250 most-recorded macrofungi, ranked, for review (`frdbi_gap.py --csv`) |
| `docs/frdbi-top-300.csv` | The same to 300; 247 covered, 53 not |
| `data/frdbi-records.csv` | Every FRDBI taxon and its record count, exported 2026-09-22 |
| `data/frdbi-genera.csv` | Genus → fungus / micro / host / slime-mould / lichen, so the ranking can be filtered |

## Commands

```bash
# Tests — run these before any commit
python -m pytest ml/tests server/tests -q
cd app && npm test && npm run typecheck

# API (stub backend)
cd server && uvicorn app.main:app --reload

# Mobile client
cd app && npm install && EXPO_PUBLIC_API_URL=http://<lan-ip>:8000 npx expo start

# The client in a browser -- how the screenshots in docs/screenshots were taken
cd app && EXPO_PUBLIC_API_URL=http://127.0.0.1:8000 npm run web

# Companion ebook -- fill its field data from the taxonomy
python scripts/build_ebook.py --ebook <book>.html --out draft.html

# The screenshots and the shareable walkthrough. Both are GENERATED from a
# running app -- start one with scripts/try_it.py first -- and both go
# stale silently, because a page renders perfectly while showing last
# month's palette over this month's claims.
node scripts/screenshots.js && python scripts/icon_sheet.py \
  && python scripts/screenshots_pdf.py
python scripts/capture_walkthrough.py --out docs/walkthrough.json
python scripts/build_walkthrough_page.py

# See it work -- no GPU, no dataset, no network, nothing mocked
python scripts/demo.py
```

Training needs a GPU and is documented in `docs/ROADMAP.md`.

## Gotchas

- **`pandas .unique()` returns Arrow-backed strings.** `np.random.shuffle` on
  one can silently duplicate entries. Convert with
  `np.asarray(..., dtype=object)` first. This caused a real observation-leak
  bug; there is a regression test.
- **A GBIF match above species rank must never become a taxon key.** GBIF's
  occurrence search is inclusive of descendants, so a genus-rank `usageKey`
  does not fetch nothing — it fetches *the whole genus* under one species
  label. `resolve_gbif_key` used to log a warning and return the key anyway,
  which would have filed every death cap in Britain as a blusher, with
  healthy-looking counts the whole way down and nothing downstream able to
  detect it: the images really are mushrooms. `judge_match` is now a pure
  function of the payload, refuses any rank but SPECIES, refuses FUZZY
  (fungal binomials differ by a letter or two across different species) and
  is tested offline.
- **The live API broke three things the offline tests could not.** Found on
  the first real run, 2026-09-23. (1) Every licence string carries a
  `/legalcode` suffix — 300 of 300 sampled — which the positional parser read
  as `version="legalcode"` and rejected, so the fetcher would have refused
  every image and raised "Manifest is empty — check taxon keys and network
  access", pointing at the network. (2) `identificationVerificationStatus` is
  absent from GBIF's iNaturalist export entirely, so the research-grade filter
  would have discarded the whole dataset while looking like quality control;
  it now rejects only an explicitly lower grade, and the research-grade
  property comes from iNaturalist's publication policy, which this code
  cannot verify. (3) *Helvella crispa* has four competing authorships, three
  DOUBTFUL, so `/species/match` falls back to `usageKey: 5` — the **Fungi
  kingdom** — at confidence 99. The rank check caught it; a confidence check
  never would have. Synthetic fixtures were wrong in exactly these ways.
- **A synonym key returns no occurrences, not fewer.** GBIF indexes
  occurrences against the accepted usage, so `judge_match` follows
  `acceptedUsageKey`. *Inocybe erubescens* (DEADLY) matched EXACT at
  confidence 100 to a key with **0** occurrences; its accepted usage
  *Inosperma erubescens* has 82. `UnresolvedDeadlySpecies` does not fire —
  the name resolved perfectly — so the species would have fallen below
  `--min-images` and left the label space in silence.
- **Following synonyms can merge two of our species onto one key.**
  `CollidingTaxonKeys`. GBIF treats *Clitocybe dealbata* as a synonym of
  *C. rivulosa*, and *Inocybe lilacina* as a synonym of *I. geophylla*, while
  this taxonomy carries all four separately — two of them DEADLY. Downloaded
  together, every image is filed under both labels: silent label noise the
  risk-weighted objective cannot see. The build refuses. It is a taxonomy
  question, not a download one.
- **Never pass `--country GB`.** It is the intuitive choice for a British app
  and it wrecks the dataset. Measured: zero images for *Clitocybe rivulosa*,
  *Cortinarius orellanus* and *Tricholoma pardinum*, one for *Entoloma
  sinuatum*, against 38–171 globally; *Amanita phalloides* 309 vs 8,617; 52
  species below `--min-images 40`. A death cap photographed in France is the
  same fungus, and the geographic prior comes from the metadata branch.
- **`image_source: "danish_atlas"` replaced `"any"` for three species on
  2026-10-19, and it is a *restriction*, not a widening.** *Lepista nuda*
  (1,142 Danish images against 0 on iNaturalist), *Clitocybe rivulosa* (329,
  DEADLY) and *Amanita vaginata* (227). The photographs were already coming
  from the Danish atlas -- `any` reached them by dropping the dataset filter
  entirely, so they arrived with no stated determination standard attached.
  Naming the dataset recovers one: the Danish Mycological Society publishes a
  verification process (peer agreement weighted by recorder track record, then
  confirmation by the atlas's experts), which is more than `any` ever had.
  *Exidia thuretiana* and *Neoboletus luridiformis* have zero images there too
  and stay on `any`; neither is dangerous, and a test now asserts no DEADLY or
  SERIOUS species is left on an unnamed source.
- **A null `dataset_key` no longer means "not iNaturalist".** It means `any`.
  `SpeciesQuota.source` carries the name, because `if quota.dataset_key` cannot
  tell a third named source from no source at all -- the run log had been
  inferring exactly that.
- **The Danish records put the photographer one level down, and CC BY-NC needs
  a credit.** Their occurrence `rightsHolder` is null on every record sampled;
  the name is on the *media* record as `rightsHolder` and `creator`. Reading
  only the occurrence, as the code did, filed 1,995 CC BY-NC images with nobody
  to credit -- a licence breach rather than a cosmetic gap. `_attribution`
  falls back media-then-occurrence and returns None rather than an empty
  string, so a genuinely missing credit stays visible in the manifest.
- **`image_source` is per species, and defaults to iNaturalist.**
  *Clitocybe rivulosa* has 11,661 GBIF occurrences and 1,068 with images and
  **zero** in the iNaturalist dataset — iNat observers do not identify to it.
  Martin's decision, 2026-09-23: keep the ivory funnels separate and source
  them elsewhere, so both carry `image_source: "any"`, which drops the
  `datasetKey` filter for those two alone. Everything else keeps it, because
  the research-grade property comes from iNaturalist's publication policy and
  widening trades it away. The manifest records `dataset_key` per image so
  the difference stays visible rather than averaging out.
- **Both collisions were resolved by DROPPING one side, not by pinning.**
  This entry used to say the opposite — that *Clitocybe dealbata* → 2531056
  and *Inocybe lilacina* → 3331644 were pinned to their own usages so both
  halves of each pair survived. Checked against the file on 2026-10-27 while
  the first real dataset was building: **neither species is in the taxonomy,
  and the only pinned `gbif_key` in all 244 entries is *Helvella crispa* →
  2554614.** So the ivory funnels are represented by *C. rivulosa* alone
  (DEADLY) and the fibrecaps by *I. geophylla* alone. The collision cannot
  recur because there is nothing left to collide.
  That is a defensible resolution and a different one from what was written
  down, and the difference matters to a reviewer: the label space now
  **follows GBIF's synonymy** on both pairs rather than splitting against
  it. If a mycologist says the British field guides are right to treat them
  as four species, re-adding two of them is the change — and `frdbi_gap.py`
  ranks *Inocybe lilacina* at 2,883 records, missing, with two dangerous
  species already in its genus.
- **One of the two was re-added on 2026-10-29 and folded back in the same
  day, and the reason it came back out is the one that should have decided
  it first.** Martin asked for *Inocybe lilacina* separate, reversing his
  2026-09-23 merge; he then made the point that settles it -- the white and
  lilac forms of the *geophylla* complex are **notoriously hard to separate
  visually and want a microscope or sequencing**. A photograph classifier
  therefore cannot learn the distinction, and no question the interrogation
  engine can ask resolves it: the only declared difference is colour, and
  geophylla's `cap_colour` union already spans it. Both halves are SERIOUS,
  so a user saw the same hazard line either way.
  Supply was never the obstacle, which is why measuring it did not answer
  the question: iNaturalist holds **385** image-bearing occurrences under
  lilacina against **933** under geophylla, both well clear of
  `--min-images`. The split would simply have divided 1,318 photographs
  between two labels a network cannot tell apart. `risk_weight` already
  prices that confusion at **0.5** -- same genus, both hazardous -- which is
  the file saying it is a nuisance rather than a danger, and a nuisance is
  not worth half the training data.
  **The lesson is which fact decides.** The entry below recorded that GBIF
  and Species Fungorum both call lilacina a synonym, and treated that as a
  nomenclature question to be worked around with a pin. For a photograph
  classifier the operational fact is whether the two can be told apart **in
  a photograph**, and nothing in this file was asking that. Ask it before
  splitting any pair.
  `cap_colour` on *I. geophylla* stays WIDE, which is now its original
  reason again rather than a holding position.
- **Pinning a key was never the whole fix, and that part survives the
  reversal.** While both halves were in, `gbif_key` had to be pinned to
  3331644 or `judge_match` follows `acceptedUsageKey` to 3330851 and
  `CollidingTaxonKeys` refuses the build. But pinning silences the guard
  without separating the photographs: GBIF's occurrence search is inclusive
  downward and a synonym sits under its accepted usage, so geophylla's pull
  contains every record determined as lilacina -- **2,846 with images, every
  one carrying `speciesKey` 3330851**, a subset of geophylla's 5,524.
  Pinned and left alone, those would have been filed under *both* labels,
  and `drop_duplicates(subset=["image_url"])` would have handed each shared
  photograph to whichever species was paged first.
  So **the 2026-09-23 pinning would not have worked either** -- the entry
  above calls dropping a side defensible and pinning the alternative, and
  pinning alone was never an alternative. `_determined_elsewhere` in
  `sources.py` is the other half and is still in the code: the record's own
  `taxonKey` is the recorder's determination, `acceptedTaxonKey` is where
  the backbone sends it, so each species keeps only what was determined as
  itself. It costs nothing for the species that share a key with nothing,
  and it is what would make *C. dealbata* re-addable **if** a mycologist
  says the two ivory funnels are separable in a photograph. That question,
  not the nomenclature, is the one to ask.
- **A species added to the taxonomy is INERT until a retrain, and that is
  not a reason to skip the entry.** `labels.json` fixes run4-b32 at 244
  classes; the taxonomy is 245. The server reads names from `labels.json`,
  so nothing breaks and nothing changes — the classifier simply has no
  index that means *I. lilacina* and can never offer it as a candidate.
  Two consequences. *I. geophylla*'s `cap_colour` union still carries
  `Purple` and `Pink` and was deliberately **left wide**: tightening it is
  the coherent move once lilacina is reachable, and doing it now would let
  a user holding a lilac fibrecap contradict the only candidate the model
  can actually produce. And `scripts/recover_labels.py` now refuses run
  four's width, correctly — 244 against 245 is exactly the "species were
  filtered out" case. `test_label_space.py` sizes its fixture from the
  taxonomy rather than restating 244; a test that hardcodes the label
  space's size tests the size.
- **Six species have ZERO iNaturalist images, and it is not a key problem.**
  *Lepista nuda* (6,773 images elsewhere), *Amanita vaginata* (2,354),
  *Exidia thuretiana* (645), *Clitocybe rivulosa* (1,068), *C. dealbata*
  (233), *Neoboletus luridiformis* (119). All resolve to ACCEPTED
  species-rank keys; faceting iNaturalist's own records by species under
  *Lepista*, *Collybia*, *Clitocybe* and *Amanita* finds none of them. The
  likely reason is that iNaturalist carries these as **species complexes**
  ("*Amanita vaginata* group"), and a complex has no species-rank record to
  export. That is worth noticing rather than routing around: these are
  species the largest fungal photo community in the world declines to
  identify to species level, which is the same judgement this app's
  `dangerous_group` verdict makes. All six carry `image_source: "any"`.
  Check for this symptom whenever a species comes back with no images —
  `scientificName` on the occurrence API is unreliable (it returns nothing
  for *Amanita phalloides*, which has 8,617 by key), so diagnose with
  `taxonKey` and facets.
- **`image_source: "any"` means images come from arbitrary hosts.** The ivory
  funnels' photographs live on `svampe.databasen.org`,
  `mushroomobserver.org` and `www.artsobservasjoner.no`, none of which a
  restricted network policy allows by default. On the first live sample run
  all 24 of their images failed and `fetch_images` reported "Retained 59 of
  83" and carried on — two DEADLY species had silently left the dataset. It
  now names the failing hosts and raises an ERROR listing any species that
  lost every image; a test pins that.
- **Resolution is a reviewable artefact, not a step.** `--resolve-only`
  writes `data/gbif-keys.json` with every match and every refusal's reason.
  Run it before the download: it takes a minute, and it is the point where a
  name silently becomes the wrong fungus. A refusal is fixed by setting
  `gbif_key` on the species by hand, having checked the key.
- **An unresolved DEADLY species stops the build.** `UnresolvedDeadlySpecies`.
  Dropping it is not a smaller dataset, it is a hole in the safety layer — a
  species the model cannot name is one the app cannot warn about, and every
  lookalike edge pointing at it goes slack.
- **The quota is counted in images; the split is counted in observations.**
  So `max_images_per_observation` (default 4) is what stops a species
  reaching a 400-image target off twenty fruiting bodies. `--min-observations`
  reports species that clear `--min-images` on photographs of the same few
  records; their validation score says almost nothing.
- **Splits are on `observation_id`, never on image.** If accuracy looks too
  good, check this before believing it.
- **`character_states` is complete for all 271 species and UNREVIEWED
  throughout.** Derived from the taxonomy's own `notes`, not from a
  mycologist, except for the dangerous 21 above. Complete is not reviewed:
  `reviewed_by` is still null and `/health` still reports
  `taxonomy_reviewed: false`. The remaining 1,104 rows are the review left.
- **Describing a species makes it *dismissable*, never easier to confirm.**
  An undescribed species gets likelihood 1.0, so it already drifts upward
  whenever a rival is contradicted — "a consistent answer never boosts"
  cuts both ways. Measured on *Entoloma sinuatum*'s missing `gill_colour`:
  a confirming "yellow gills" answer took it 30% → 45.3% both before and
  after it was described, identically. What changed was the *contradicting*
  answer — "brown gills" left it at 45.3% before and takes it to 24.9%
  now. I first wrote this up the other way round, as though describing it
  had unlocked the confirmation; the numbers say otherwise.
- **"Both halves described" applies per *character*, not per species, and a
  missing character is invisible.** `gill_colour` was simply absent from
  *E. sinuatum*'s `diagnostic_characters`, so the worksheet never emitted a
  row to leave blank — an absent character looks like nothing rather than
  like a gap. `python scripts/evidence_audit.py` now finds these; run it
  after adding a dangerous species.
- **The audit's headline is that nothing is stranded.** All 201 dangerous
  lookalike edges share at least one character described on both sides, so
  the engine can always separate them; a test pins it. The ~900 one-way
  asymmetries it also reports are a depth backlog, not holes — each is a
  pair that is already resolvable by some other character. That also puts
  *E. sinuatum*'s gap in proportion: it was one of 507 of the same shape,
  not a unique fault. `Clitocybe rivulosa`, `C. dealbata` and
  `Galerina marginata` head the backlog.
- **Both halves of a lethal pair must be described, or evidence only works
  one way.** With just the deadly half described, nothing could contradict the
  safe lookalike, so answers could move mass *away* from a lethal candidate
  but never toward one: a user describing a death cap (volva, white spore
  print, white gills) moved it 0.300 → 0.300. With both halves, 0.300 → 0.965.
  There is a test pinning this; don't strip the safe-half states as redundant.
- **The list-width convention differs by role, and follows from the risk
  matrix.** For a *deadly* species a contradiction pushes it down, so lists are
  **generous** — omitting a state it can show would falsely dismiss something
  lethal. Galerina lists all four ring states; the death cap lists five cap
  colours. For the *safe half* of a pair a contradiction pushes the safe
  species down, moving mass back toward the deadly one, so lists are **tight**
  — the cost of error there is a false alarm, not a missed poisoning. Where
  the notes make no positive claim, the entry is omitted.
- **Contradiction has three tiers, mirroring the risk matrix's 1 / 100 / 1000.**
  `INCONSISTENT` 0.25, `SERIOUS_INCONSISTENT` 0.40, `DEADLY_INCONSISTENT` 0.55.
  The probability floor applies to DEADLY only, because rule 3 is about death.
- **A consistent answer never boosts.** Evidence eliminates; it cannot
  manufacture confidence the classifier did not supply. So an answer matching
  a species moves nothing on its own — it only bites by contradicting rivals.
  Tests that expect a matching answer to promote a species are wrong.
- **Question selection and answer application are one model, deliberately.**
  `expected_gain` simulates every answer through the real `reweight`, so the
  engine cannot recommend a character its own update would ignore. Before
  this, selection scored characters by whether candidates *declared* them,
  and the top question for the funeral bell against the sheathed woodtuft was
  `substrate` — which both show identically. Don't reintroduce a separate
  heuristic for selection.
- **Two likelihoods, for two different jobs.** `likelihood_for` is the
  safety-floored one used to *update* a ranking; `PREDICTIVE_MISMATCH` (0.05)
  is the sharp one used only to guess *what a user will say* when averaging
  over possible answers. Reading the floors as probabilities implies a blusher
  is 25% likely to look blue, which buries the informative answers under
  absurd ones.
- **`Question.expected_information_gain` is bits; `Question.priority` is the
  sort key.** They were one field, which let the dangerous-pair bonus publish
  a near-zero-information question to the client as a high-scoring one.
- **The catalogue gained nine options on 2026-10-12, and what that bought
  is *dismissability*, not identification.** Martin's review found twelve
  rows holding a state the options could not express — soap and coconut
  smells, dark red latex, larch, a punctate stem, black bruising, pink and
  black caps, violet gills, cinnamon pores — so those rows were blank or
  forced onto the nearest wrong value. Adding the options does **not** mean
  a matching answer now confirms the species: a consistent answer never
  boosts, and the rivals are mostly undescribed for these characters, so
  "Larch" against the other boletes moves nothing at all. What changed is
  that a *contradicting* answer can now rule them out, where before no
  answer could touch them. *Suillus grevillei* on an oak answer: 34% →
  11%. Two tests pin it.
- **Adding an option contradicts every species that does not list it.**
  Which is the dangerous direction for a DEADLY species, because the
  existing lists were written against the old option set.
  `Larch` would have pushed *Cortinarius rubellus*, *Tricholoma equestre*
  and *T. terreum* down for growing where they do in fact grow; `Pink` and
  `Violet or lilac` would have done it to *Inocybe geophylla*. Six lists
  were widened to compensate, marked `claude-option-widening` rather than
  attributed to Martin, and a test asserts each one carries the new option.
  **Check this before adding any further option.**
- **Two of the twelve were declined on purpose.** `Hazel`, because
  "Mixed broadleaf" already covers it and adding single broadleaf trees as
  peer options turns that catch-all into something a hazel answer
  contradicts. And `Moderately spaced` on `gill_spacing`, because a middle
  bucket in a binary a non-expert cannot judge reliably would create a
  contradiction channel against *Clitocybe rivulosa* — DEADLY, listed
  `Crowded` — for no identification gain. *Lactarius pyrogalus*'s row stays
  blank instead.
- **How much guidance a character carries is a safety property, and it was
  distributed backwards.** A consistent answer never boosts, so a wrong
  option does not merely fail to help -- it contradicts every species that
  does not list it, and if one of those is deadly a guess has moved mass
  away from something lethal. Measured 2026-10-29 against what each
  character actually gates: `volva` had 216 characters of `how` and a
  safety note for **2** deadly species, while `ring` had 74 and no note for
  **5**, `cap_surface` 53 for **5**, and `habitat` 106 for **5**.
  All three now have both, written from what the deadly species actually
  declare rather than from general field advice -- which makes the traps
  specific:
  **`ring`.** *A. phalloides* lists only `Firm skirt-like ring`, *A.
  virosa* that plus `Faint zone only`, and both *Lepiota* firm/faint/none.
  So `Cobwebby fibres` contradicts **four** deadly species at once and
  `No ring` contradicts two -- and a ring withers to a faint line or
  washes off in rain, which is exactly when a beginner answers `No ring`.
  **`cap_surface`.** *C. rivulosa* lists only `Smooth and dry`, *I.
  erubescens* only `Fibrous`, both *Lepiota* scaly/fibrous/smooth. So
  `Slimy or greasy` contradicts four at once -- and a dry cap looks greasy
  in the rain. Weather is the trap, and the note says so.
  **`habitat`.** Three deadly species list only `No trees nearby` and
  `Mixed broadleaf`; the two webcaps split conifer against broadleaf. So a
  user in mixed woodland who names the nearest single tree contradicts
  three of them, and `Mixed broadleaf` is the honest answer when several
  kinds are around.
  **No new option was added**, and that was the first instinct. `QuestionCard`
  already carries "I can't tell / skip this" on every question -- its own
  comment calls it "the control that keeps a user from guessing" -- so an
  in-list `Can't tell` would be a second route to the same thing. The three
  notes end by pointing at it instead, and a test asserts both that they do
  and that it is still there.
  **The notes do not make ordinary questions alarming**, because
  `interrogation.py` already sends `safety_note` only when the question
  `resolves_dangerous_pair`. Checked rather than assumed: `habitat` asked
  about a pair of boletes arrives with an empty note.
  `test_character_guidance.py` names the three characters still without a
  note -- `gill_type`, `cap_colour`, `size`, two deadly species each -- in
  an allowlist rather than lowering the bar past them, with a second test
  that fails when the allowlist stops naming anything real. `cap_colour` is
  the one to do next: colour is the least reliable character in the
  catalogue, it shifts with age and wet, and the death cap depends on it.
- **One of those notes shipped an UNDERCOUNT, and nothing was checking.**
  Found 2026-11-21. `cap_surface`'s safety note said "slimy or greasy"
  contradicts **four** of the deadly species; it contradicts **five**.
  *Gyromitra esculenta* declares `cap_surface: ["Brain-like or folded"]`,
  which is a real option on that character, so an answer of `Slimy or
  greasy` rules it out exactly like the other four -- and it had simply
  never been counted. The note was understating how much a wrong answer
  costs, in the one sentence written to warn about it.
  The general fault is the one this file keeps meeting: **a count written
  into prose is a hand-kept copy of a fact that lives in the taxonomy.**
  `test_character_guidance.py` now computes all three from
  `taxonomy.seed.json` and requires the prose to agree -- `ring` (2, the
  two the note opens on), `cap_surface` (5) and `habitat` (3) -- with no
  expected number restated anywhere in the test, so a species added,
  dropped or re-described fails the test that owns the sentence. Confirmed
  failing on the old "four" rather than assumed to.
  The counts are of species that **declare** the character: one that
  declares nothing cannot be contradicted, because an undescribed
  character gets likelihood 1.0. So "deadly species gated by this
  character" and "deadly species in the label space" are different
  numbers, and the note means the first.
- **Some answer options are non-observations, not states.** `volva`'s "I cut
  it off" and `cortina`'s "Can't tell" are in `uninformative_options` and get
  a likelihood of 1.0. Without that, the commonest field mistake — cutting the
  stem base off — would have pushed the death cap from 0.50 to 0.355 against a
  field mushroom. Any new option meaning "I could not look" must be added
  there; a test asserts no committed state is one.
- **Filling the table is a worksheet job, not a code job.** `python
  scripts/character_states.py emit` writes `docs/character-states-worksheet.csv`
  (1,215 rows, deadliest first, and it preserves answers already in the sheet);
  `import` validates and writes back. A state that is not exactly one of the
  character's answer options is refused, because it would store cleanly and
  never match anything.
- **`import` is authoritative and wipes states not in the sheet.** Writing
  `character_states` straight into the JSON and then running `emit`/`import`
  silently removes them. Add a species' states by filling its worksheet rows,
  not by editing the taxonomy — a round trip must be lossless or the sheet
  stops being the source of truth.
- **`lookalikes` may only reference species in the label space**, and a test
  enforces it. A lookalike outside the label space goes in `internal_note`
  instead, where it doubles as the candidate list if the label space grows.
- **Softmax cannot detect out-of-distribution input, and that is why
  `ood.py` exists.** Softmax depends only on *differences* between logits, so
  shifting every logit down leaves it byte-identical while the network has
  recognised nothing. The old check read top-1 probability and accepted both
  cases at p=0.98. Free energy (`-logsumexp(logits)`) keeps the magnitude and
  separates them. Compute it on **raw logits** — before temperature scaling
  and before softmax — or the signal is gone.
- **The energy threshold is fitted on known species only, not on negatives.**
  `fit_energy_threshold` takes the rate of *false unknowns* it will accept
  (default 5%), because the out-of-distribution inputs that matter are the
  ones nobody thought to collect. An unfitted detector reports
  `fitted: False` and the safety layer falls back to the old top-1 rule
  knowingly; it must never invent a threshold.
- **Views are averaged, not minimised.** One well-framed photo must not vouch
  for a set that is otherwise unreadable.
- **And the averaging is worth 6.9 points of top-1, measured.** Run five's
  own test split, over the 3,000 test observations carrying more than one
  image: **82.4% on one view, 89.3% averaged**. The gain *grows* with the
  count rather than fading -- +5.2 points at two views, +7.6 at three, +8.7
  at four -- and the single-view baseline *falls* as the count rises (84.9%
  -> 79.0%), because people take more photographs of the things that are
  hard to identify. Averaging rescues exactly those. Deadly probability mass
  moves by hundredths of a point, so the warning is not changing along with
  the name.
  `python scripts/view_gain.py` reproduces it from committed data in a
  second, with **no GPU, no pod and no dataset** -- the third question
  `predictions.npz` has answered that could not have been asked at all
  otherwise, and the second that reversed a decision.
  **It was written to check a guess, and the guess was wrong.** The stem
  base got a fourth photo slot on 2027-01-01, and I withheld it from the
  classifier on the reasoning that averaging in a close-up of a muddy stem
  base would drag the ranking toward whatever that frame looked like. That
  is a real mechanism and it is not what the data says. The model is trained
  on up to four images per iNaturalist observation -- `max_images_per_
  observation` -- so it has already seen whatever angles observers upload,
  base shots included. **All four views are sent.**
  What the measurement does **not** isolate is image *type*: the extra
  frames in an iNat observation are whatever that observer took, so this
  shows more views of the usual mix helps, not that a deliberate base
  close-up does. It is enough to retire the objection, not enough to claim
  the opposite.
  The general fault is the one this file keeps meeting from the other side.
  Four separate notes above say *do not compare across splits*, *a test that
  compares two numbers it also supplies is not a measurement*, *thin is not
  the same as hard*. This was the same error in its cheapest form: **a
  plausible mechanism, stated as a finding, with the data to check it
  already committed.** Cost of checking: one script, no hardware. Ask what
  would settle it before writing down what you expect.
- **A question is usually answered after the mushroom has gone, and the app
  was holding the evidence back.** A spore print takes two to twelve hours;
  a log entry reopens weeks later. The user is then answering `volva` or
  `gill_attachment` from memory -- while their own photograph of exactly
  that part sits in the log, unshown. `ResultScreen` rendered only the cap.
  `QuestionCard` now takes an `evidence` photograph and
  `app/src/lib/characterViews.ts` maps all 35 characters to the view that
  holds the answer. `null` is a real answer there and the honest one for
  ten of them -- a smell, a taste, a cut face, the trees within ten metres.
  **Showing a photograph that cannot contain the answer is worse than
  showing none**, because it invites somebody to answer from a picture that
  does not hold it. `server/tests/test_character_views.py` fails when a
  character exists in `characters.py` and not in the map, so a new question
  cannot arrive with no decision made, and it pins `volva -> base`: that
  mapping is the fourth slot's whole purpose.
- **The middle tab is a raised camera button, and it deliberately does NOT
  open the camera.** 2027-01-01, Martin's call after a competitor sweep:
  PictureMushroom and the bird loggers all put one prominent control in the
  centre of the bar, and Funga's `Observe` -- already the middle tab and the
  initial route -- was a 24pt outline glyph with the same weight as Home and
  Me, so the thing the app is *for* read as one of three equals.
  **What it does is the one place this differs from the apps it copies.**
  In those the centre button is a shutter: one tap, one photograph, one
  entry. Here it navigates to the capture screen, for two reasons that are
  this project's own. The classifier is handed every view and averaging
  them is worth **6.9 points of top-1**, so a shutter button teaches
  one-photo capture at exactly the moment the measurement says the
  opposite. And the stem base slot carries "do not cut it at ground level",
  which `characters.py` calls the single most important check in mushroom
  foraging -- **it has to reach the user before the knife does**, which
  makes it a capture-screen job, and a button that goes straight to the
  shutter skips the only screen that sentence lives on.
  It is a `tabBarButton` rather than a floating control of its own, so it
  stays a TAB: same navigation, same selected state, same back behaviour,
  and nothing else has to know it is there.
  **The label stays "Observe".** Both references say Log or Identify.
  Identify promises an answer, which is the one thing this app will not
  guarantee -- the same reasoning that ruled out FungID and Mushroom Finder
  when the app was named.
  **And the label was 9pt off the bottom of the screen, which no test here
  could see.** vitest cannot render a tab bar. Measured in the running
  client at 390x844: the navigator draws its own labels at y=832, ending
  exactly on the viewport's bottom edge; at `theme.font.tiny` with a
  positive `marginTop` this one sat at **y=838** and fell off. It is an
  explicit `fontSize: 10` -- the navigator's own default, which is why it is
  a number rather than a token -- with a negative offset, and a test pins
  the *shape* of that fix rather than the pixels, because restoring
  `theme.font.tiny` "for consistency" is exactly what would break it again.
  The general rule is the one this file keeps meeting: **a fault that only
  shows in a rendered client has to be measured in one.**

- **The fourth photo slot is the stem base, and the hint is an instruction.**
  "Do not cut it at ground level -- lever the whole thing out and brush the
  soil off." It had no slot at all until 2027-01-01: it was asked about
  three screens later as the `volva` question, by which time the mushroom
  has usually been cut and the evidence destroyed. `characters.py` calls
  that check the single most important in mushroom foraging and the app
  already treats "I cut it off" as *I could not look* rather than *there was
  nothing there* -- so **the instruction has to reach the user before the
  knife does**, which is a capture-screen job and not a question-screen one.
  Still only the cap is required. Making the rest mandatory trains people to
  photograph anything at all to get past the screen.
- **The client never reads pixels; the server samples the patches.** Pixel
  access is awkward in React Native, so `/spore-print/match` takes the photo
  plus two regions as fractions (`x,y,w,h`) and samples them with PIL. The
  statistic is a **median**, not a mean — a deposit on paper picks up dust
  specks and glare, and one bright speck on a black print drags a mean toward
  grey, which is a different chart entry.
- **The spore print timer is a stored timestamp, not a countdown.** The wait
  is 2–12 hours, far longer than an app session, so everything derives from
  one `startedAt` in AsyncStorage. A countdown does not survive the process
  being killed. `waitStatus` is pure and the storage accessors each swallow
  their own failure.
- **A matched spore colour is never auto-submitted.** The match returns a
  suggestion beside the manual list and the user picks. Spore print colour is
  what separates an *Amanita* from a young *Agaricus*, so the app proposes and
  the person decides.
- **The book cover was the front page until 2026-09-29, and is not any
  more.** Martin asked for the photograph off the first screen.
  `CoverHeader.tsx` and `assets/cover.jpg` are gone, replaced by
  `AppHeader.tsx`: serif title, the book's gold rule, tagline, and the
  emergency button. What mattered about the removal is what had to survive
  it — **the emergency route was pinned to the cover's top corner** because
  it is the one control that must never need a scroll, and deleting its
  host is exactly how an app silently loses its panic button.
  `app/test/emergencyRoute.test.ts` now guards it at the source level,
  because vitest cannot drive the RN renderer.
- **The app is `Funga`; the book stays *What's That Mushroom?*** Martin's
  call, 2026-10-27, after checking the UK register himself. *Funga* is the
  fungal counterpart to flora and fauna, proposed in the mycological
  literature around 2018 and pushed since by the IUCN among others toward
  "fauna, flora and funga" — so it reads, to the exact people whose review
  is blocking release, as someone who has read their literature. Two
  practical reasons it beat the alternatives. **Five characters against
  twenty**, where a home screen label truncates at about twelve: the old
  name read `What's That M…` under the icon forever. And it **promises
  nothing** — every other candidate (FungID, MycoID, Fungi Finder, Mushroom
  Finder) said "we will tell you what this is", which is the one thing this
  app refuses to do, so the name would have needed walking back on the first
  screen it appeared on. *My Mycologist* was rejected outright: claiming to
  be a mycologist while no mycologist has reviewed the taxonomy is the
  over-claim the product exists to reject.
- **The tagline's initials spell FUNGA, and the app never says so.**
  2027-01-02, Martin's idea and his pick of the candidates:
  **"Fungi Unnoticed, Now Given Attention"**, replacing *"I'll tell you
  when I can't tell."*
  **What the change fixes is a claim this file and `AppHeader.tsx` had both
  been making that was not true.** Both say the tagline exists because
  *Funga* tells a beginner nothing about mushrooms -- and the old tagline
  did not mention mushrooms either. It carried the *thesis*, not the
  *subject*; the word was rescued further down by the "Photograph a
  mushroom" button. `masthead.test.ts` pinned the sentence, so the string
  was guarded and the property it was there for was not. The test now reads
  `TAGLINE` and requires the subject in it.
  **The expansion is deliberately never written on screen**, and a test
  scans the JSX for "stands for" and "acronym". *Funga* is a real word --
  the fungal counterpart to flora and fauna -- and being a real word is the
  whole reason it beat FungID: it reads as literate to the exact people
  whose review is blocking release. A masthead that spells the acronym out
  tells a mycologist the name was built from the sentence rather than taken
  from their field, which is the one reading the name was chosen to avoid.
  The initials are a thing to notice, not to explain.
  **Two words are barred from the expansion, and both for rules already
  in this file.** `Named` at N, because the home screen dropped its `named`
  tile in November for claiming a NAMER when there is only a classifier on
  an unreviewed label space -- putting it in the masthead would undo that
  in larger type. And `Gathered` at G, because gathering is picking and
  picking is a meal. Whoever rewrites this next will reach for both.
  **Martin's steer was to get off the refusal for one screen.** The first
  set of candidates were all about uncertainty, and he asked for ones that
  were not: every other line in the app is about what it will not do, and
  the front page is where that becomes a posture rather than a product.
  Nothing is lost -- the thesis panel below still states the three claims
  and the Learn index is in the same voice.
  **Measured in the running client rather than assumed**, because a longer
  string in a fixed 132pt band is exactly the fault vitest cannot see: one
  line at both 390x844 and 360x780, box 251x17 at y=107, `scrollW ==
  clientW` so nothing is clipped, and 8pt of the band left under it.
  `docs/logo/BRIEF.md` still quotes the old tagline as the seed of logo
  concept 6. That is a record of a review round and is left alone;
  rewriting it would falsify what was said at the time.

- **The name is written in two places, not one, and the second is the one
  users see most.** `APP_NAME` in `AppHeader.tsx` is the in-app title;
  `expo.name` in `app/app.json` is the **home screen label**, and nothing
  keeps them in step. Change both. The tagline beside `APP_NAME` now carries
  the work the name used to do — "Funga" tells a beginner nothing about
  mushrooms, which is the accepted cost, paid for by the tagline in the app
  and the subtitle in the store.
- **`slug`, `package.json` name, the bundle identifiers and the dataset
  builder's `USER_AGENT` were deliberately left as `whats-that-mushroom`.**
  They are infrastructure identifiers no user reads, and changing a slug
  breaks the Expo project link.
- **The bundle identifiers are `uk.co.fungaapp.app`.** Both of them --
  `ios.bundleIdentifier` and `android.package` in `app/app.json`. A bundle
  id is permanent once published to either store, and reverse-DNS
  convention says use a domain you control, so this one is only honest
  once `fungaapp.co.uk` is registered. **Martin registered it on
  2026-11-21**, so the identifiers are now honest and nothing in
  `app/app.json` has to move. £3.99 at 123-reg, WHOIS privacy included --
  which matters, because Nominet otherwise publishes a registrant address
  for a non-trading individual, and this app invites incident reports from
  strangers.
  **Check the spelling against the identifiers before trusting a report
  that it is done.** He first said "fungapp.com", which is a different
  name twice over -- one `a` and the wrong TLD -- and `uk.co.fungaapp.app`
  is reverse-DNS for the `.co.uk`, not for that. It was a typo, confirmed
  the same day. A bundle id is permanent once either store publishes it,
  so a one-letter difference between the domain and the identifier is not
  a thing to assume away.
  **It was `uk.co.funga.app` until 2026-11-08, and the reason it moved is
  that `funga.co.uk` is gone.** `funga.com` was never available either --
  it belongs to Funga PBC, a US forestry startup, and taking their
  namespace would be squatting and invites an argument that costs more
  than a domain.
  **The evidence took two searches, and the first one did not say what it
  looked like it said.** Martin searched "Fungaapp", reported "there is no
  funga.co.uk", and the screenshot's own search box read `Fungaapp` -- a
  result for a different string is not a negative result, and this is a
  permanent identifier. The second search, for `Funga.co.uk`, settled it:
  123-reg prints a large "Add to Cart" card for an available name, as it
  did for `fungaapp.co.uk`, and for `funga.co.uk` it printed **no card at
  all**, only alternatives.
  **Three of those alternatives are traps.** `funga.uk.com` is *not a UK
  domain* -- `uk.com` is a plain second-level domain CentralNic resells
  subdomains of, so registering it buys a name inside somebody else's
  namespace, which is the exact fault that ruled out `funga.com`. And
  `funga.shop` and `funga.buzz` at 84p are first-year loss-leaders that
  renew at £36-45.
  **The app's name is unaffected.** `APP_NAME` is still `Funga` and
  `expo.name` is still `Funga`. The `app` on the end of the domain is an
  infrastructure identifier of the same kind as the `whats-that-mushroom`
  slug, and no user ever reads either.
- **The title's typeface is loaded but never awaited.** `useFonts` reports an
  error as well as a loading state, and a front page that will not render
  because a font did not arrive is worse than a title in the platform serif.
  `theme.cover.display` names the family; React Native falls back on its own.
  `theme.cover` keeps its unused values (`ground`, `byline`, `displayItalic`)
  because the ebook generator shares them.
- **A history row names a species only under a `species` verdict.** Including
  `dangerous_group`, where the result screen *does* name both halves of the
  pair — naming both is a warning while the refusal is on the screen beside
  it, but in a scrolling list weeks later it is two guesses to choose between.
  `summarise` in `observationLog.ts` enforces this and a test pins it.
- **A stored confidence carries the model version and calibration state it was
  produced under.** Rule 4 along the time axis: saying "uncalibrated" once, at
  the time, does not survive into a history row. `caveats` compares an entry
  against `/health` and reports both facts separately rather than picking a
  worst case. When the service is unreachable it still reports the
  calibration one — that needs nothing to compare against — and stays silent
  about drift rather than guessing either way.
- **Log writes are serialised.** Every one is read-modify-write over a single
  AsyncStorage blob, and the result screen saves on arrival and again after
  each answer. Without the queue, twenty overlapping saves collapse to one;
  there is a test that fails if the queue is removed.
- **The client has a test suite now** (`cd app && npm test`, vitest).
  AsyncStorage is aliased to an in-memory double in `vitest.config.ts`, so
  storage behaviour is tested rather than mocked away. Only modules free of
  the RN renderer are covered.
- **The disclaimer's version is a hash of its own text.** Change a word and
  every stored consent goes stale and is asked again, because agreeing to an
  older statement is not agreeing to a newer one. Three of the statements are
  conditional on `model_loaded`, `calibrated` and `taxonomy_reviewed`, so
  training a model or getting the taxonomy reviewed re-asks by construction —
  that is intended, the terms genuinely changed.
- **Each acknowledgement is ticked on its own; there is no "accept all".** One
  blanket agreement is a formality, and a formality is what people learn to
  tap past. `isComplete` requires every key individually and a test pins that
  an empty list cannot satisfy it — a disclaimer that failed to load must not
  read as one with nothing to agree to.
- **The emergency screen is the one hardcoded, offline, ungated string in the
  app.** Everything else a user reads is served so one copy exists. This is
  the exception: the screen that must never fail is this one, a wood is where
  the network is not, and it sits above the consent gate because someone
  whose child has eaten something is not going to complete an onboarding flow.
- **The report form checks for a medical emergency before it submits.** Not
  only on the server's reply — the reply needs the network. A yes to "has
  anyone eaten it" or "is anyone unwell" turns the screen into the emergency
  guidance. The server flags it too, and its confirmation text deliberately
  does not thank anyone for their feedback.
- **Incident severity is derived from the taxonomy, never claimed.** A report
  naming a DEADLY species the app did not warn about is `dangerous_miss`
  whatever the wording; a dispute of a warning is `dangerous_false_alarm`,
  which is lower priority and never zero, because a warning nobody believes
  protects nobody. Nothing ever writes a report into the taxonomy.
- **The observation log stores `speciesKey`, not just the name.** Reports are
  graded by looking those up server-side. With names in place of keys every
  candidate is unrecognisable, and a disputed warning grades as a warning that
  never happened — the opposite classification.
- **`notes` is rendered verbatim to users.** Rationale, policy and review
  flags go in `internal_note`, which is never surfaced.
- **The ebook's field data is generated, never hand-copied.** The book and
  the app make the same claims about the same species, and two hand-kept
  copies drift. `scripts/build_ebook.py` fills the empty slots from
  `data/taxonomy.seed.json` and writes a *new* file: it never overwrites a
  slot that already has content, so the author's words survive a re-run, and
  it marks everything it writes plus a page banner, because a printed guide
  carries no `taxonomy_reviewed: false` the way `/health` does.
- **The book prints no taste.** `OMITTED_CHARACTERS` in the generator. The app
  can ask for a taste because the interrogation engine checks first that no
  deadly candidate holds mass (rule 5); a page cannot make that check, so
  "Taste: mild" under a bolete is an unconditional instruction to eat. The
  author's own `notes` may still mention one — that is their prose, rendered
  verbatim here exactly as the app renders it.
- **Most of the book's rows come back empty, and that is the taxonomy talking.**
  114 of 338 field rows fill. `character_states` holds only what separates a
  species from its lookalikes — it was built as a classifier tiebreaker, not
  as a field guide — so `habitat`, `season` and `smell` are thin. The run
  prints the per-row tally of what it left blank; that list is the review
  queue, not a bug. Filling it means the worksheet and a mycologist, not code.
- **Count the lethal pairs too; 135 was never right.** `scripts/species_list.py`
  reports **271 species, 120 lethal lookalike pairs** as of 2026-10-29 (112
  before the day started, 113 while *I. lilacina* was briefly separate, 121
  with the batch of 27, 120 once lilacina was folded back in). The "135
  lethal pairs" below is stale in the same way the 247-species figure was,
  and from the same cause — prose written once and not re-derived. The
  script prints both numbers in a second.
- **The label space holds all 200 of the most-recorded British macrofungi,
  plus the twelve from the top 300 whose genus already held something
  dangerous.** 244 species, 135 lethal pairs. `frdbi_gap.py --top 300` now
  runs; the genus table was extended for it. The skeleton is still the danger
  graph; frequency filled it in.
- **The grisette is why the twelve were added.** *Amanita vaginata* has a
  clear white volva and no ring, so "a bag at the base means danger" — the
  first rule anyone learns about *Amanita* — is wrong about it, and the
  label space had no name for it at all. Demo scene 8: the engine asks about
  the ring, not the volva (all three candidates have a volva, so it
  separates nothing), "No ring" moves it 44% → 57%, and the verdict stays
  `dangerous_group` because a deadly candidate still holds 23.6%. Rule 3 is
  not a threshold on the leader.
- **Raising a species' toxicity can invalidate the width of its state
  lists.** *Tricholoma terreum* and *Entoloma rhodopolium* went TOXIC →
  SERIOUS on 2026-09-23 (Martin's call, both had been flagged here as open
  review questions). Their lists had been written **tight**, because the
  convention makes lists tight for the safe half of a pair — which they were
  no longer. *E. rhodopolium* listed only `Pink` gills when *Entoloma* gills
  are pale before the spores mature, so a young one would have contradicted
  itself and pushed a SERIOUS species down. Widened. The contradiction tier
  moves on its own (`SERIOUS_INCONSISTENT` 0.40 rather than `INCONSISTENT`
  0.25); the list width does not, and has to be revisited by hand.
- **All twelve were added as the non-deadly half, so their state lists are
  tight.** They exist to give the mass somewhere accurate to go inside a
  genus whose dangerous members were already there and, in several cases,
  were the genus's *only* members: every small tawny *Galerina* was a funeral
  bell, every common webcap was an orellanine one.
- **244 species is a much bigger training problem than 79.** The 50–70% top-1
  expectation below was set for a label space a third of this size and is now
  optimistic. Many of the additions are separable only under a microscope
  (the two Crepidotus, the two Ganoderma) or are resupinate crusts with no
  cap, gills or spore print for the interrogation engine to ask about. That is
  a reason to watch risk-weighted error rather than accuracy, which is rule 6
  anyway.
- **`scripts/demo.py` hands its rankings in, so it does not notice the label
  space changing.** Tripling it from 79 to 235 left the output byte-identical,
  because no scene asks the taxonomy how big it is. If a change ought to show
  up there, add a scene that exercises it — scenes 7 and 8 exist for that.
- **Never add a common species without the dangerous thing it resembles.**
  The label space is a graph. Adding the field mushroom without the death cap
  makes the app *more* dangerous, not less: it teaches a name the model will
  reach for and withholds the one it should have refused over. `frdbi_gap.py`
  prints, for every candidate, the dangerous species already known in its
  genus, precisely so this is hard to forget.
- **FRDBI ranks host plants above every fungus.** It records associations, so
  beech leads the whole database at 124,946 — and cattle, horses and rabbits
  are in there too, because dung fungi are recorded against what produced the
  dung. A "top 100" taken without filtering is a list of trees.
- **Filtering happens at genus, and an unclassified genus counts as nothing.**
  `data/frdbi-genera.csv`. Eighteen thousand species cannot be judged by hand;
  a genus can be checked by somebody. The failure mode is silent, so two tests
  guard it: no unclassified taxon may out-record the `GUARDED_DEPTH`th
  macrofungus, and every genus in the label space must be classified `fungus`
  however rare it is. Cortinarius and Galerina were both unclassified on the
  first pass — the orellanine webcaps and the funeral bell.
- **`GUARDED_DEPTH` must track the depth actually in use.** It sat at 100
  while the working depth was 250, and eight unclassified taxa were sitting
  above the 250 cutoff the whole time — four of them real macrofungi (dog
  stinkhorn, beech tarcrust, leafy brain, conifercone cap). The test passed
  throughout. A guard shallower than the working depth reports on somewhere
  nobody is standing.
- **The gap report listed a DEADLY species we already hold.** FRDBI has
  adopted the *Collybia* recircumscription of the ivory funnels and GBIF's
  backbone has not -- `/species/match` on *Collybia rivulosa* returns the
  **genus**, confidence 95 -- so `frdbi_gap.py`, which matches on strings,
  reported *Clitocybe rivulosa* as a species to add. Acting on that would
  have put one fungus in under two names and merged its photographs under
  both labels: the failure `CollidingTaxonKeys` exists to refuse, reached
  through the one report whose job is to say what to add. `SYNONYMS` now
  carries it, `possible_renaming` prints a prompt whenever a missing name
  shares an epithet with something already held, and a test refuses a label
  space species appearing in the missing list. Generic reshuffling in the
  agarics is not finished and FRDBI tracks it faster than GBIF does, so
  expect more. Coverage at the top 250 is **210 of 250**, not 209.
- **`scripts/label_space_candidates.py` prices the gap before anyone fills
  it.** `frdbi_gap.py` says which species are missing; it cannot say whether
  any of them could be *learned*, which is the question that decides the
  work -- the *Lepiota* lesson, where the obvious reading was a quota to
  raise and the measurement said iNaturalist held 74 occurrences in total.
  `docs/label-space-candidates.csv`, measured 2026-10-29 over the 40 missing
  from the top 250: **27 ordinary additions**, 7 thin on iNaturalist, 3 that
  `judge_match` refuses and need a key pinned by hand (*Collybia odora*,
  *Polyporus badius*, *Cantharellus tubaeformis* -- the last two resolve to
  a GENUS and a CLASS at confidence 99, the *Helvella crispa* case twice
  over), 2 with **zero** iNaturalist images and thousands elsewhere
  (*Daedalea quercina* 0 against 12,329, *Mycena acicula* 0 against 1,549 --
  the complex pattern again), and 1 thin everywhere.
- **The batch of 27 landed on 2026-10-29, before run five.** Martin's call,
  after the sheet above priced it. `docs/label-space-candidates.csv` is
  regenerated and now lists the **13** that are left: 7 thin on
  iNaturalist, 3 needing a key pinned by hand, 2 with no iNaturalist
  images at all, 1 thin wherever you look. FRDBI top-250 coverage went
  **210 -> 237 (95%)**, top-300 **247 of 300**. (*I. lilacina* is not among
  the 13 and never was: it sits at rank 152 of the top 300, and it is in
  the label space as part of *I. geophylla*.)
  Four things worth knowing about the batch.
  **No DEADLY or SERIOUS species was added**, so the warning graph did not
  change shape -- what grew is the set of ordinary species the model can
  name instead of guessing at, which is where coverage comes from. Lethal
  pairs went 113 -> 121 all the same, because eight of the 27 declare a
  lookalike edge to something lethal: the wood mushroom and both green
  brittlegills against the death cap, the bulbous honey fungus and the
  spectacular rustgill against the funeral bell, the meadow puffball
  against the destroying angel, the cedarwood waxcap against the ivory
  funnel, the scurfy deceiver against the white fibrecap. Those edges are
  the point. **Never add a common species without the dangerous thing it
  resembles** is the rule they exist to satisfy.
  **Every one of those eight edges needed a character described on both
  sides**, or `evidence_audit.py`'s "nothing is stranded" guarantee breaks
  and no answer can lift the refusal. Checked rather than assumed: the
  audit reports **0 stranded** across 120 pairs, and `volva` is doing most
  of the work -- a green *Russula* answering `Neither` is what separates it
  from a death cap, which is also the check a field guide gives.
  **159 worksheet rows went in under `claude-top250-batch`**, which is in
  `NOT_A_REVIEWER`. The batch is now the bulk of what a mycologist has in
  front of them (165 of 1,363 rows are Claude's rather than a reviewer's),
  which is the argument for getting the review scoped before adding more.
  **One of the 27 is a synonym.** *Mensularia radiata* carries
  `accepted_name: Xanthoporia radiata`, both nomenclators agreeing, making
  ten rows in `docs/nomenclature-check.csv` rather than nine.
- **Adding species is cheap and a label space is not.** Each entry is an
  hour of unreviewed mycology and none of it reaches a user until the
  dataset is rebuilt and a model retrained -- `labels.json` fixes what is
  served, so an unseen class is inert rather than broken. The retrain also
  ends comparability with run four, which is the one model whose evidence is
  committed. So the batch wants doing **once, immediately before run five**,
  not species by species.
- **The top 250 says what to add; the danger graph says what cannot be
  dropped.** 208 of the label space's 244 are in FRDBI's top 250; the other
  36 are too rarely recorded to reach it, and **9 of the 10 DEADLY species
  are among them** — only the death cap makes the ranking. A label
  space trimmed to the top 250 would hold the field mushroom without the
  destroying angel and honey fungus without the funeral bell. Rarity is
  part of why those species poison people.
- **Nothing that writes a toxicity into a file may use `.value`.**
  `Toxicity` is an `IntEnum` with DEADLY 4 and NO_RECORDED_TOXICITY 1, so
  `.value` in a spreadsheet is an unlabelled 1–4 scale whose dangerous end
  reads like the good one. `.name` everywhere.
- **A report must not reassure past its own warning.** `frdbi_gap.py`
  correctly printed that eight unclassified taxa out-recorded the cutoff and
  then, forty lines later, printed a hardcoded "All below the cutoff, so none
  of them belongs in the top N". The `--csv` output now refuses to write at
  all while intruders exist: a spreadsheet outlives the terminal warning it
  came with.
- **Lichens are a fourth kind, added at `--top 300`.** *Xanthoria parietina*
  is recorded 1,443 times and is on every churchyard wall in Britain. It is a
  fungus with no cap, no gills and no spore print, so calling it a macrofungus
  would put it in a list of species to add, and calling it a leaf spot would
  be false. Same argument as slime moulds, same out-of-scope answer, same free
  source of OOD negatives. *Lichenomphalia* is the edge case and goes the
  other way — lichenised, but what it puts up is an omphalinoid mushroom with
  a cap and gills.
- **`INEDIBLE` became `NO_RECORDED_TOXICITY`, and stopped being rendered.**
  Refusing to say "edible" was only half of rule 1: "Not assessed as safe"
  was still a safety verdict, attached to 157 of the 244 species, and the
  app cannot see what the user is holding in either direction. Silence
  cannot be misread as an endorsement, cannot be misread as a warning, and
  cannot be disputed — which is the liability argument as well as the honest
  one. The value still exists because the risk matrix, the dangerous-pair
  logic and incident grading all need it;
  `test_no_user_facing_path_makes_an_inedibility_claim` pins both halves,
  including that the category has not quietly disappeared.
- **Slime moulds are neither fungi nor hosts, and are photographed anyway.**
  Fuligo, Lycogala, Ceratiomyxa. They can never be identified here, so what
  the app owes them is the out-of-scope answer rather than the nearest
  mushroom — which makes them a free source of the negatives `ood.py` is
  otherwise short of.
- **Expect 50–70% species top-1** on a first training run, with genus accuracy
  notably higher. 95% means a leak.
  **Measured 2026-10-27: 87.9% top-1, 97.4% top-5.** The band above was
  written pessimistically and the first real run cleared it by twenty
  points. `scripts/check_splits.py` came back clean on the manifest that
  produced it -- no observation, image URL or file in two splits -- so it is
  not the leak the 95% line warns about. A ViT-Base pretrained on
  ImageNet-21k, fine-tuned on 244 visually distinctive species, simply does
  better than the note assumed.

## Related

A copy of this project also exists on the `claude/fungi-identification-ai-app-43w7xp`
branch of `mhawkes1/ibp-management-system`, kept as a frozen backup. **Do not
edit it** — this repo is the working copy. The IBP repo is an unrelated
school safeguarding system that happens to have hosted this project's first
commits.
- **The client had never been rendered until 2026-10-19, and three things were
  broken that no test could see.** Every one was invisible to vitest, which
  cannot drive the RN renderer, and to the Python suite, which never loads the
  client. (1) `expo-font@57.0.4` against Expo SDK 51 threw
  `registerWebModule is not a function` before the first frame — the version
  Metro had been warning about on every start. (2) `Alert.alert` with buttons
  is native-only, so `chooseSource` was a no-op in a browser and every photo
  slot was dead. (3) `appendPhoto` sent React Native's `{uri, name, type}`
  FormData shape, which a browser stringifies to `"[object Object]"`, so the
  upload failed in a way the server reads as a malformed request rather than a
  missing file. The lesson is the obvious one: a suite that is green on a
  client nobody has launched is green about something else.
- **Both generated showcases had gone stale, and one of them could not
  help it.** 2026-11-08: `docs/screenshots/` and `docs/walkthrough.html`
  were still the October paper-and-gold palette, three palette changes
  behind, on the two surfaces most likely to be shown to somebody outside
  the project.
  The screenshots were stale because **there was no script** -- they had
  been produced ad hoc twice, rediscovering the two traps from the note
  below each time. `scripts/screenshots.js` is now committed and drives
  the real client end to end; `scripts/screenshots_pdf.py` binds the set.
  Four things the first run of that script got wrong, all of them the
  traps in a new shape: the consent gate opens onto **Observe, not Home**,
  so the capture screen was filed as `03-front-page.png`; the field notes
  are the screen *after* the photo slots; the emergency and result screens
  sit **above** the tab navigator, so there is no tab bar to leave by and
  `goBack()` walked out of the app (reload instead -- consent and the log
  are in localStorage); and the spore print guide is reached from a **log
  entry**, not from the capture screen, because the result-screen route
  only appears when the next question happens to be `spore_print_colour`,
  which depends on the stub.
  The walkthrough was worse, because its palette was **hand-copied** from
  `theme.ts` into the page's `--app-*` block. `build_walkthrough_page.py`
  now derives it, refuses when a mapped key has left the theme, and
  refuses when the page still uses a `var(--app-*)` nothing defines --
  which `--app-gold` had been doing since gold left the palette, resolving
  to nothing at all rather than to an error. Same argument as the ebook's
  field data: two hand-kept copies of one fact drift, silently.
  **The page's prose is not generated and had drifted too** -- it named
  run four and `ml/runs/run4-b32/MODEL_CARD.md`. Regenerating does not fix
  prose; read it.
- **Driving the real client found a 1.12:1 label on the emergency
  screen.** `callHint` was one style shared between the filled 999 button
  and the outlined 111 one, so "Seriously unwell" was `textMuted` on
  `danger`: invisible, on the one screen that must never fail, under the
  control somebody reaches for when a child has eaten something. Exactly
  the October cream-on-cream fault -- a label borrowing a colour that was
  only ever right because the ground happened to suit it -- and nothing in
  the suite could see it, because vitest cannot render the screen and a
  contrast test over `theme.ts` knows which colours exist, not which are
  put on top of which. `call999Hint` is `onAccent` (8.66:1) and
  `emergencyRoute.test.ts` resolves each `<Text>`'s composed style list and
  requires the effective colour on that button to be `onAccent`. Checked
  that it fails on the old code rather than assuming it.
- **The masthead photograph had NEVER been displayed as composed, and
  three rounds of re-cropping were spent on the symptom.** 2026-11-08.
  `styles.photo` was `{...StyleSheet.absoluteFillObject, width: undefined,
  height: undefined}` -- the native idiom for stopping an `<Image>` sizing
  itself to its source. On React Native Web it does the **opposite**: read
  out of the DOM in the running client, the element kept the asset's
  intrinsic **1200x406** inside a 390x132 header, so `overflow: hidden`
  showed a corner of the photograph at about 3x and `resizeMode="cover"`
  never applied at all.
  **That was the real cause of "the moss looks too close up"**, which
  Martin said three times. Each time it was answered by re-cropping the
  asset -- bottom third, top of frame, a taller band, back to 132 -- and
  each time the app showed the same zoomed corner, because the asset was
  never what was on screen. The sphagnum rendered correctly is markedly
  wider than any crop produced while chasing it.
  Nothing in the suite could see it. The asset is the right shape, the
  component references it correctly, the band renders, and every contrast
  figure measured off the asset described an image the app was not
  showing. `masthead.test.ts` now reads the `photo:` declaration -- scoped
  to the declaration, because the explanatory note beside it contains the
  words `width: undefined` and a whole-file scan matches the prose.
  Confirmed failing on the old code rather than assumed to.
- **Five of Martin's own frames were tried as the masthead and the
  sphagnum was kept.** 2026-11-08, his call after seeing all five rendered
  as the real band: a haircap moss close-up and four of small bonnets on
  moss. Worst-case contrast under the actual glyphs, at the shipped 0.30
  scrim -- sphagnum **3.12**, haircap 2.48, and the four mushroom frames
  2.09 to 2.34, all of them hitting blown-white cap in the text zone.
  The best of the mushroom frames was the wide pair: 10.18 behind the
  mark and open space under the title. What rules it out is **not** the
  contrast but the composition rule above -- its two bonnets sit at the
  left and right edges, which is exactly what a 360pt phone crops. The
  sphagnum is the only candidate whose subject is everywhere, so no device
  width can take anything out of it.
  **Trying them is what found the fill bug**, which is the better reason
  to have done it. Three re-crops had failed to change the screen and the
  fourth attempt made that impossible to keep explaining away.
  A mushroom on the front page is also still the composition the note in
  `AppHeader.tsx` argues against -- but that argument was written about
  the book cover's cep, a prize edible lit as a portrait, and a *Mycena*
  on moss does not make the same implication. If a frame is ever chosen,
  that is the distinction to make rather than the rule to cite.
- **And the band is 390pt wide, not 306.** It is full-bleed: it pulls back
  out through HomeScreen's 24pt gutters with a negative margin, so it
  spans the screen. `HEADER_WIDTH_PT` was the *content* width from the day
  the band was first cut, and `masthead.test.ts` asserted the same wrong
  number, so the pair was self-consistent and the test passed while
  `cover` ate 22% of the band's height.
  **A test that compares two numbers it also supplies is not a
  measurement.** The width came out of the running client this time:
  360x132, 390x132 and 430x132 on the three phone widths.
  **There is no single correct aspect**, which is the part worth keeping.
  The container's shape is the device width over 132, so it runs 2.73 to
  3.26; whichever aspect the asset is cut at, `cover` crops the other way
  somewhere. 390 is the reference and splits the difference at about 13%
  either way. What follows is a composition rule rather than a constant:
  **keep the subject out of the outer eighth on every side.** A frame
  whose interest sits at the left and right edges loses it on a small
  phone -- which is the one real objection to the two-bonnet candidate.
- **`docs/screenshots/` is generated by driving the real client**, not mocked
  up — Playwright against `npm run web` with the stub backend, which is why
  the species names in it are meaningless and the refusal logic around them is
  not. Regenerate rather than edit. Two gotchas if you do: react-navigation
  keeps earlier screens mounted but hidden, so a text selector must filter on
  `isVisible()` or it resolves to a twin on a previous screen; and
  `fullPage: true` stops at the viewport because React Native Web scrolls an
  inner container rather than the document, so the viewport has to be made
  tall enough for the whole screen and the result trimmed.
- **Every `Pressable` now declares an `accessibilityRole`**, and
  `app/test/accessibility.test.ts` keeps it that way. Eleven of thirty-six
  were missing one — the primary action on the field-notes screen, the
  "I can't tell / skip this" control, and *every* control on the spore print
  screen, which is the flow that asks a user for twelve hours. Without a role
  the control is readable but not announced as activatable, and it is skipped
  by element-type navigation.
  **The first audit of this said 31, and that was wrong.** A regex scanning
  to the first `>` ends the tag at the `>` inside `onPress={() => …}`, so it
  reported controls that *do* declare a role. The test tracks brace depth.
  Any future count of JSX attributes has the same trap in it.
- **Rule 1 reaches the consent text, and a test did not.**
  `test_no_user_facing_path_makes_an_inedibility_claim` scans what `assess`
  returns, which is where `INEDIBLE` used to surface. It never read
  `disclaimer.py`, where "the strongest thing it says about any species is
  that the risk has not been assessed" survived the September purge — a soft
  edibility verdict in the most-read text in the app, shown to every user
  before first use. `test_the_disclaimer_makes_no_inedibility_claim_either`
  now covers it across all eight service states.
- **The palette went from near-black to paper on 2026-10-19, and inverting it
  broke every primary button at once.** Screens wrote
  `color: theme.colour.background` for the label on a filled gold button,
  which was only ever correct because the background happened to be
  near-black; on paper each one turned cream on cream. `onAccent` and
  `onDisabled` now name the role instead of borrowing a colour. The same
  inversion also made the *no-hazard* candidate stripe darker than a TOXIC
  one — it fell through to `textMuted` — so the species the app has nothing
  to say about was the loudest thing in the list. `app/test/theme.test.ts`
  pins the emphasis ordering and the contrast ratios, including AAA (7:1)
  for `danger` on every ground it appears on: the dark theme's `#e5484d`
  reads at about 3:1 on paper, so the warning that matters most would have
  been the hardest thing on the screen to read.
- **Green is chrome, never a verdict.** `POSITIONING.md` kept green out of
  the palette altogether because green is the colour of permission. The light
  theme brings woodland greens back for the header ground and the
  how-to-photograph advice, and bars them from anything that names a species
  or states an outcome. A hue test in `theme.test.ts` fails on any new
  palette colour that is dominantly green and not declared chrome, which is
  how `confident` — a teal-green meaning "reasonably confident in the
  identification" — was caught and replaced with slate blue.
- **`POST /incident` is rate limited, and a medical report is never limited.**
  `server/app/ratelimit.py`, five an hour per client by default. A report
  declaring that someone ate it or is unwell bypasses the limiter entirely,
  is not counted against the ordinary quota, and so cannot lock the reporter
  out of filing the defect report afterwards. The check reads the request's
  own flags rather than the triaged severity, so it happens before any work.
  A limiter that silently discarded those would turn the one route that must
  always work into the one that fails under exactly the conditions that
  produce a flood. Six of the thirteen tests are about that exemption.
  Two deliberate limitations, written down so they are not read as
  oversights: the counter is in memory, so more than one worker makes the
  limit `n_workers x limit`; and `X-Forwarded-For` is ignored unless
  `WTM_TRUST_FORWARDED_FOR` is set, because a caller-supplied header would
  hand anyone a fresh quota while reading as protection.
- **A refused attempt is not counted.** Otherwise a buggy client in a retry
  loop holds itself out forever, which punishes the broken caller far harder
  than the malicious one — who simply changes address.
- **`server/tests/conftest.py` resets the limiter between tests.** Without it
  the eighth test in a module to file a report fails because the third one
  spent the allowance, and the failure moves whenever tests are reordered. It
  resets rather than disables, so a test filing more reports than a real
  client would still meets the limit.
- **The client shows the server's `detail`, not the raw body.** `handle` in
  `api.ts` used to render `Request failed (429). {"detail":"..."}`. On the
  report screen that message is the one telling a frightened person how to
  get through, so the JSON around it is not acceptable noise.
- **`accepted_name` records a synonym without displaying one.** Nine species
  carry a name both the GBIF backbone and Species Fungorum Plus call a
  synonym — *Inocybe erubescens*, DEADLY, among them. Martin's call,
  2026-10-19: keep displaying the familiar name, which is what the British
  field guides and the companion book use and the one a beginner can look up,
  and record the accepted one alongside so the data is not quietly wrong.
  **"Alongside" means invisible.** Showing a user two names for one mushroom,
  in an app whose job is reducing confusion, is the opposite of the point —
  and it would put a name beside a species that no identification here was
  made against. Same mechanism as `internal_note`: the loaded `Species` never
  carries it, pinned at both the object level and the HTTP level. The
  training data is unaffected either way, because the fetcher resolves
  through `acceptedUsageKey` and already downloads the accepted taxon.
  A test keeps the field in step with `docs/nomenclature-check.csv`, since
  the CSV is regenerated against GBIF and the field is written from it by
  hand; and another refuses an `accepted_name` equal to the name already
  shown, because a synonym of itself reads to a reviewer as a checked name.
- **One of the nine is not routine, and is for the reviewer.**
  *Russula nigricans* is a synonym of *R. adusta* in both sources, while
  British field guides treat the blackening and winecork brittlegills as two
  species — so the fetcher is currently filing *adusta* images under this
  label. Deliberately not resolved: accept the merge, split by pinning
  `gbif_key` as the ivory funnels were, or leave it. Neither is dangerous, so
  it is data honesty rather than safety. `docs/SPECIES.md` asks for a view on
  it under "Names the nomenclators have moved".
- **The training config had ten keys nothing read, and was missing two the
  code does.** Audited 2026-10-19 before the first paid GPU run;
  `ml/tests/test_config.py` now checks both directions, because neither
  failure shows up in a run that completes successfully.
  The misleading ones: `mixup_alpha: 0.2` and `cutmix_alpha: 1.0` sat there
  for months while the training loop used hard targets throughout, so anyone
  reading the file would conclude the model had seen augmentation it has
  never seen — `losses.SoftTargetRiskLoss` is written and **nothing calls
  it**. They are 0.0 now, with the allowlist in the test carrying the reason.
  The duplicated ones: `min_images_per_class`, `max_images_per_class`,
  `val_fraction`, `test_fraction` and `split_on` are decided by
  `fungi_ml.data.prepare`'s own CLI flags, not here. The values matched
  prepare's defaults, so the mirror was invisible — editing one here would
  silently have had no effect. `eval.topk` was the same trick:
  `evaluate.py` takes `(1, 3, 5)` as a function default and no caller passes
  the config value.
  **The two that were missing matter more.** `train.risk_strength` is what
  makes the model different from an ordinary classifier, and `train.py` read
  it with a `.get(..., 1.0)` fallback, so nobody tuning a run ever saw it.
  `data.taxonomy` likewise, defaulting to a relative `../data/...` that only
  resolves because the documented command is run from `ml/`.
- **Checkpoint selection really is on risk, not accuracy.** `best_risk` /
  `metrics["risk"]` in `train.py`, asserted by a test that also refuses
  `best_acc`. `output.save_top_k` was removed rather than implemented: a
  top-k selected on the wrong metric is a footgun, not a feature.
- **A colour that is not a token escapes every contrast test.**
  `SporePrintScreen` set a patch label's background to a hardcoded
  `rgba(0,0,0,0.6)` with `theme.colour.text` on top. Correct while the
  palette was near-black; near-black ink on a near-black scrim the moment it
  went to paper — invisible, on the labels telling a user which box holds the
  spore deposit and which holds the white card. `theme.test.ts` now fails on
  any colour literal outside `theme.ts`, which is the only way the palette
  stays a one-file change.
- **`photoScrim` is dark in every palette, because what is under it is not
  themed.** It dims a user's photograph so a label can be read against
  whatever they happened to photograph, so text on it is `onAccent` and never
  `text` — asserted, in both directions.
- **A reporter is told what happened without anyone storing their address.**
  `GET /incident/{id}`; the reference is the whole credential. That is the
  privacy answer as much as the engineering one — writing to people later
  means holding personal data on somebody whose only involvement was telling
  us we were wrong. The response carries an outcome and a note a person wrote
  and nothing else: no free text of theirs, no contact, no species, nothing
  about any other report, because a uuid4 is unguessable but is exactly the
  sort of string people paste into a forum.
- **An outcome is appended, never written over the report.** The log is
  evidence, and that applies to the outcome too: a status quietly changed
  from `fixed` to `no_change` is the record nobody could trust. Status is a
  fold over every line for an id. `IncidentStore.all()` filters on the
  *update* marker rather than a report one, because lines written before
  updates existed carry no `record_type` and a positive test would have
  silently dropped every historical report.
- **A `medical` report is never shown a ticket state**, and
  `scripts/incidents.py answer` refuses to touch one. "Investigating" shown
  to somebody who said their child had eaten something is the same mistake as
  a confirmation that thanks people for their feedback.
- **`scripts/incidents.py list` sorts worst first, then oldest first.** A
  newest-first queue buries the report that has been waiting longest, which
  is the one most likely to be the one you are failing.
- **`./scripts/try_it.sh` is one command from a fresh clone to the app in a
  browser.** It exists because the project had instructions for running each
  piece and nothing that ran the whole thing — and because every screenshot
  in `docs/screenshots/` was produced by a machine driving the app, which is
  not the same as anybody having *used* it. A safety argument you have only
  read is one you have not checked. That gap is what let three fatal client
  bugs sit behind a green suite for months.
- **The launcher is `scripts/try_it.py`, not the `.sh` beside it.** The bash
  version came first and quietly assumed macOS or Linux — Windows has no bash
  unless you install one, and the person this was written for is on Windows
  and has never opened a terminal. Python is already a hard requirement, so
  the launcher may as well be written in it. Two Windows details the shell
  version hid: `npm` is a `.cmd` shim that `subprocess` will not find bare,
  and `sys.executable` is the only reliable way to re-enter the interpreter
  that is actually running.
- **`docs/walkthrough.html` is a *recording*, not a demo, and that was the
  whole decision.** Martin is on Windows and has never opened a terminal, so
  he asked whether the app could be shown through a link. Three options: a
  mock-up, a JavaScript reimplementation of the safety layer, or a recording
  of real responses. The reimplementation is the tempting one and the worst —
  two copies of the one piece of code this project cannot afford to get
  wrong, drifting apart silently. A recording cannot drift; it can only go
  stale, and it stamps its own capture date so you can tell.
  `scripts/capture_walkthrough.py` hits a running API (start it with
  `scripts/try_it.py` first) and writes every response verbatim to
  `docs/walkthrough.json`; `scripts/build_walkthrough_page.py` slims that into
  the page's single JSON block. Same arrangement as `build_ebook.py`, same
  reason. **Regenerate both after anything that changes what a user reads** —
  a trained model, a disclaimer edit, a toxicity change — or the page is
  showing last month's app over this month's claims.
- **The walkthrough gained an Observe section on 2027-01-01, and it is the
  one thing on that page that is a photograph.** Asked to show the new tab
  bar there, the answer was that the page has no tab bar to update and
  never had one -- its mock is a `phone-head` and a `phone-body`, and the
  only `tablist` in the file is the page's own verdict picker. **Drawing
  one would have depicted a control the app does not have on those
  screens**: `Consent` and `Result` are root stack screens in `App.tsx`,
  siblings of `Main`, so the tab navigator is not under either, and
  `App.tsx`'s own note says leaving the bar up "would invite a tap to
  Observe in the middle of reading a lethal-pair refusal". That is the
  `AppHeader` fault -- a file claiming a control that is not on the screen
  it describes -- and it was one edit away.
  The real gap was different and worth filling: the page picked up at the
  verdict, so somebody sent the link saw five refusals and never saw where
  a user begins. Section three is `docs/screenshots/01-observe.png`, and
  the rest of the page is still a recording.
  **The builder injects it as a data URI; it is not pasted.** The page is
  one self-contained file because the whole point of it is a link, so a
  relative `<img src>` works in the repository and breaks the moment it
  reaches anybody -- the favicon has been a data URI for the same reason.
  Injecting also means a regenerated screenshot reaches the page on the
  next build, where a pasted base64 blob would be a third hand-kept copy of
  a fact that already lives in two places. `embed_shot` refuses when the
  element is missing and when the screenshot is, both confirmed firing.
  **Inserting a section renumbered five others**, which is the kind of
  hand-kept sequence that silently goes wrong, so a test now asserts the
  numbers run One..Eight in order. Another derives the section's "6.9
  points" from the two percentages `api.ts` states rather than restating
  it, which is the captions' own arrangement.

- **The page's chrome is themed and the phone inside it is not.** `--app-*`
  tokens are copied from `theme.ts` and are never redefined under
  `prefers-color-scheme: dark`, because the app is paper in every palette and
  a dark mock-up is a picture of something that does not exist.
- **It renders rule 1 rather than describing it.** No hazard line appears on a
  `NO_RECORDED_TOXICITY` row — the slimmer passes the enum *name* through and
  the page's `HAZARD` map simply has no entry, exactly as `hazardLabel` has
  none. If a future edit adds one "for completeness", that is the rule broken
  on the most-shared surface the project has.
- **The follow-up section exists because the honest result was the
  surprising one.** Answering the `dangerous_group` question lifts the
  refusal to `uncertain` on all four answers *and* moves the destroying angel
  **up**, 24% to 26–27%, with the deadly warning still on screen. The pair
  partner was contradicted, so the mass had to go somewhere. Showing only the
  verdict improving would have been the flattering half of a true thing.
- **The Fungarium's card art is the user's own photograph, and no species
  illustration will ever be drawn.** Martin's question, 2027-01-02: how
  hard would 271 mushroom illustrations be, or should he supply photos?
  **The cost was never the drawing.** An illustration is a mycological
  claim that nothing in this project can scan. The Learn posts are a typed
  module in the repo precisely so `content.test.ts` can run rule 1 over
  every word; a website was refused because claims would live where no
  diff reaches. A drawing is further out still -- no test sees a ring
  drawn too low, a missing volva, or free gills on a species with adnate
  ones -- and with `taxonomy_reviewed: false` still the blocker, 271
  drawings are 271 new unreviewed claims on the surface `collection.ts`
  itself calls the one people screenshot.
  **The lethal pairs make it unanswerable rather than expensive.** *A.
  phalloides* against *A. virosa*, the two ivory funnels, the *geophylla*
  complex folded back together in October because the white and lilac
  forms cannot be separated visually. A drawing that makes such a pair
  look different is a lie; one that makes them look the same is useless on
  a card. There is no correct illustration to commission.
  So a found card shows the photograph the user took -- no new claim, no
  review, no licence, and it improves at `found-again`, where two finds
  mean two photographs. That leaves exactly one drawing, the placeholder,
  and `scripts/build_collection_art.py` **imports CAP and STEM_OPEN from
  `docs/logo/mark.py`** rather than drawing a second mushroom. A test
  asserts the path data does not appear in that file at all.
  **Do not use the training images for it.** They are CC from iNaturalist
  and the Danish atlas, several CC BY-NC -- the licence breach that filed
  1,995 images with nobody to credit came from exactly there, and
  non-commercial bites if the app is ever paid. Per-card attribution on a
  wall is compliance work, not art direction.
  **Rendering the draft is what found the real fault, and reading the code
  never would have.** The first wall drew a placeholder per unfound
  species: eight empty boxes took more of the page than the six finds, and
  at 271 it is 265 behind six. That is "6 of 271 found" arriving as a
  picture instead of a number -- the thing `collection.ts` rules out on
  the home screen because ten entries on the list can kill you. Placeholders
  now only finish the current row plus one, so the count never grows with
  the label space; a test pins that and was confirmed failing on the old
  form. `docs/design/collection/wall.html` is the draft, under `docs/` and
  not `app/assets/` so no build can pick it up while the feature is parked.

- **`initialVerdict` and `dangerousPair` are on the log, and the Fungarium
  is still parked.** 2027-01-02, Martin: add the two fields, and *"the
  fungarium that we parked is great, I don't think any changes currently
  are needed while it's parked"* -- so the art, the wall draft and the
  placeholder rule above are untouched. The fields are a log change, not a
  feature: nothing renders either of them, `collection.ts` is still
  imported by no screen, and the only thing that moved in it is the note
  that used to say the fields did not exist.
  **`verdict` is where the user GOT to, which is right for a history row
  and is why neither field could be derived.** The result screen saves
  again after every answer and the entry is keyed on the observation id, so
  the last write wins; an entry reading `species` cannot distinguish a
  photograph the app named outright from a refusal three answers lifted.
  `initialVerdict` is written on the first save and carried forward by
  every later one.
  **`dangerousPair` had to come from the server**, because the pair was in
  the prose of `detail` and nowhere else and the client holds no lookalike
  graph. `SafetyAssessment.dangerous_pair` is set in the DANGEROUS_GROUP
  branch alone and `IdentifyResponse` carries it as two keys. It **names no
  species `detail` does not already name** -- both halves are candidates by
  construction, since `straddles_dangerous_pair` reads the top five -- so
  it adds the identity of the two, not the fact of them. `summarise` still
  names neither on a history row and a test pins that the keys being in a
  field changes nothing about it; the client refuses to store a pair
  against any other verdict, because a pair beside a `species` verdict is
  one the app in fact chose between, recorded as one it refused to.
  **`ENTRY_VERSION` was deliberately NOT bumped.** `isEntry` drops every
  entry whose version does not match, so a bump deletes the user's whole
  history -- and both fields are additive. The cost is permanent and is
  the honest one: on a log predating this date a card caps at `evidenced`
  and a pair card never accrues, because `liftedARefusal` treats a missing
  `initialVerdict` as unknowable and unknowable is not yes.

- **Reopening an observation WIPED every answer on it, and the spore print
  was never recorded at all.** Found 2027-01-02 while adding
  `initialVerdict`, which needed to know which save was the first.
  `ResultScreen` starts `answers` as an empty ref and saves it over the
  entry on arrival; `HistoryScreen` and `SporePrintScreen` navigate there
  with the photographs, the place, the field notes and the identity, and
  **not the answers**. So one reopen wrote `{}` across the lot.
  **The loss is invisible on the row and not invisible afterwards.**
  `reopen()` rebuilds a ranking by replaying exactly that field, so after
  one reopen the next had nothing to replay and the ranking reverted to the
  bare photograph. And `answerPastObservation` returns the entry with the
  spore print added while **`ResultScreen` is the only caller of
  `record`** -- so a colour a user waited two to twelve hours for reached
  the screen and never reached the log.
  **Measured in the running client rather than reasoned about**, because
  nothing in either suite could see it: vitest cannot render these screens
  and the Python suite never loads the client. Driven through
  `scripts/try_it.py` with Playwright -- identify, answer
  `hymenium_type: Smooth surface`, reopen -- the answer goes
  `{"hymenium_type":"Smooth surface"}` -> `{}` on the old wiring and
  survives on the new one. Confirmed on the old code rather than assumed.
  The guard is source-level, in `reopen.test.ts`, for the reason
  `emergencyRoute.test.ts` is: it reads the `navigate('Result', {...})`
  argument with a **brace counter**, because every one of those literals
  nests and a scan to the first `}` reports `identity: {...}` instead of
  the argument -- the `accessibility.test.ts` attribute trap again.
  The general fault: **a screen that rebuilds state from what it can see
  loses whatever only the stored record knows.** `reopen()` replays the
  answers through the real engine *before* the result screen is handed
  anything, so by then the answers are applied and the verdict is the
  answered one. Both facts belong to the entry. The `identity` param
  existed for exactly this reason and was the only thing passed.

- **The production mark is `docs/logo/funga-mark.svg`, written by
  `docs/logo/mark.py`.** Martin's round-five outline, picked 2026-10-27,
  with exactly one stroke removed. `python scripts/build_icons.py` derives
  `app/assets/{icon,adaptive-icon,splash-icon,favicon}.png` from it and
  nothing is touched by hand, for the same reason the ebook's field data is
  generated -- a set kept by hand drifts, and the drift shows up as a
  slightly different mushroom in the one place a user looks every day.
- **The stem is an *open* path, and reclosing it puts a line back across the
  mushroom.** A closed stem draws its own top edge as a straight line
  spanning the stem, hidden under the cap -- Martin spotted it in the
  rendered 1024 icon. Dropping the `Z` leaves an open U; the geometry is
  otherwise untouched, every control point original. Two follow-ons that
  only show at large sizes: the open ends moved from y=290 to y=292, the cap
  underside's own centreline, so each sits mid-stroke rather than just
  inside its lower edge; and they take a **butt** cap, the only ones in the
  drawing, because a round cap is a half-disc of radius 15 that bulged below
  the cap as a nub on each side. `app/test/icons.test.ts` pins the cap
  closed, the stem open and the butt cap present.
- **That fix is invisible at icon sizes**, checked with `truepx.py`: at a
  true 29 and 16 px the before and after are indistinguishable, because the
  offending line sat under the cap's own stroke. It matters at 1024, on a
  website and in print, which is where it was noticed. Do not take "looks
  identical in the app" as a reason to undo it.
- **Four things about icons that fail late, so `app/test/icons.test.ts`
  checks them now.** A missing asset stops an Expo build. **An alpha
  channel on the iOS icon is rejected by App Store Connect at upload**,
  after a build has been made, so `icon.png` is flattened to RGB and the
  test reads the PNG's IHDR colour-type byte to prove it. The Android
  foreground must *keep* its alpha, because the launcher composites it over
  `adaptiveIcon.backgroundColor` and a flattened one paints its own square
  through the mask. And both backgrounds are `#f6f3ea` rather than white:
  the mark is drawn on paper, and a white plate shows as a ring of the
  wrong cream once a launcher masks to a circle.
- **Both home tiles became ONE, and the word that had to go was "named".**
  2026-11-21. The screen had a green `named` count beside an `unnamed`
  one; it now shows a single plain card -- the observation count, with a
  sentence under it saying how many of those went unnamed.
  Martin killed the tiles after looking at a competitor's "420
  Observations / 147 Confirmed" pair, and his reason is this file's own
  argument carried one step further. "Confirmed" is wrong because it
  claims a *confirmer*; **"named" claims a NAMER**, and there isn't one.
  There is a classifier on an unreviewed label space, `taxonomy_reviewed:
  false`, and nobody who has looked at the mushroom. A big filled number
  labelled "named" reads as a score of correct identifications whatever
  the word literally means. The observation count cannot: it is a count
  of times the user pressed a button, beyond dispute and needing nobody.
  **The refusals stayed, as a sentence rather than a score.** Dropping
  them would have cost the home screen its whole statement -- an app
  whose claim is that it admits when it does not know should keep score
  of the admissions. But a number in a box is a leaderboard and the same
  fact in the app's own voice is a disclosure: *"On 147 of these I would
  not name a species"* says what the app DID. The count of finds is
  deliberately not stated at all, because that is the one that would read
  as "273 correct".
  **The green went with it**, which restores something `panelThesis`'s own
  comment already claimed: the thesis panel is now genuinely the one block
  of solid colour in the app.
  **An intermediate step is worth knowing about, because the evidence for
  it was already in the suite.** Before the tiles were dropped they were
  briefly fixed: `species` counted distinct species keys while `declined`
  counted *observations*, under labels that read as though they matched,
  so three photographs of one unidentifiable mushroom read as three on
  the right and one on the left. `observationLog.test.ts` had asserted
  `species + declined === observations` since the tally was written and
  passed **only because its fixture gave every find a different key** --
  the duplicate-species test a few lines above it proves the identity
  false. Same fault as `HEADER_WIDTH_PT`: an assertion that holds because
  of what it was handed. `tally` now returns `named` as well, the
  assertion uses it, and the replacement was confirmed failing on the old
  form (`expected 3 to be 4`). `species` is still computed and is **not
  displayed**, for the reason above.
  **His 2026-11-17 wording "species unnamed" is gone with the pair**, and
  so is the reason for it -- it existed for symmetry with "species named".
  His earlier "more information required" stays declined for the original
  reason: `declined` includes `out_of_scope`, where no further information
  helps, and `dangerous_group`, where the refusal can be permanent.
- **The Learn posts are IN the repo, and that was the whole decision.**
  2026-11-21. Martin liked a competitor's home screen carrying beginner
  articles that open a website. The idea is the most aligned thing on that
  screen -- an app whose proposition is *refusing* owes the user something
  at the moment it refuses -- and "link straight to a website post" is the
  part that was wrong.
  **A website is a second place where species claims live.** Same argument
  as the ebook's field data being generated rather than hand-copied and the
  walkthrough being a recording rather than a reimplementation: two
  hand-kept copies of one fact drift, silently. A post on *Mycena* has to
  say something about the funeral bell, and then there are two descriptions
  of a deadly species, one of them unversioned.
  **And rule 1 applies to every word of it.** Its scanner has twice been
  found covering one surface and missing another -- it never read
  `disclaimer.py`, where a soft edibility verdict survived the September
  purge in the most-read text in the app, and it never read
  `scripts/try_it.py`. A website is not even in the repository. Ordinary
  field-guide phrasing ("delicious when young", "not worth collecting") is
  a rule 1 break, and nothing would diff it.
  So the posts are a typed TypeScript module, bundled with the app, and
  `app/test/content.test.ts` runs rule 1 over them **in both directions**
  from their first day -- plus over `LearnScreen`, `PostScreen` and
  `HomeScreen`, whose thesis panel had never been scanned by anything. The
  two sentences that legitimately contain "safe to eat" are an allowlist
  with a second test that fails when an entry stops appearing, the same
  shape as `test_character_guidance.py`'s. Confirmed catching a planted
  "a choice edible is delicious" rather than assumed to.
  **Bundled, not fetched**, for the reason the emergency screen is
  hardcoded: a wood is where the network is not. Text-led cards for now;
  photographs would be bundled assets too, never remote.
  **What a post may say.** These four state facts about how the APP
  behaves -- what each refusal means, which answers contradict which
  candidates -- and naming a species in service of that is fine, because
  it describes this app rather than making a new field-guide claim. A post
  that tells somebody how to tell two mushrooms apart in the field IS a
  mycological claim, and those wait for the review `taxonomy_reviewed:
  false` is blocking on. The index says so on screen rather than leaving
  the absence to be noticed.
  **Placement: it was below the emergency button, and the rule it obeyed
  lasted a day.** The Learn card went under the red box because content
  must not push the one control that must never need a scroll further
  down the page. Martin reversed it on 2026-11-21 -- *"I want this at the
  bottom to scroll to. As not on the main screen when first upload"* --
  so the order is masthead, count, thesis, **Learn, emergency**, footnote.
  Measured in the running client at 390x844 as the app opens: the
  emergency label sits at **y 959-999** with the visible area ending at
  795, so it is **164pt below the fold** where it used to be just above
  it. One flick.
  That is the same judgement as taking it off the capture screen on
  2026-10-29, one step further, and `docs/SAFETY.md` carries both sides
  at length. The cost worth stating: Home's button is the only route a
  user meets in **ordinary** use -- the consent screen's fires once
  before first use and the report flow's is several taps into a form.
  Nothing SAFETY.md listed as kept is given up: hardcoded, offline, above
  the consent gate, more than one route. `content.test.ts` asserts the
  new order *and*, separately, that the home route exists at all, which
  is the thing that would be a loss rather than a decision.
  It is a stack screen rather than a fourth tab -- the home screen's
  photography tips were already this feature's stub, and the first post
  is their long form.
  Writing post four is what found the `cap_surface` undercount above: the
  prose had to state the numbers, which meant computing them.
- **The front page lost two thirds of its words the same day it gained
  the posts.** 2026-11-21, Martin: *"front page is very wordy... should be
  clear of clutter"*, next to a competitor's screen of photo cards.
  **The light green photography tips are gone outright**, because
  `photographing-a-mushroom` is those three bullets at length -- the
  duplication the Learn section created an hour earlier.
  **The dark green thesis panel was COMPRESSED, not deleted**, and the
  distinction is the whole of it. It was three bold claims each followed
  by a sentence of explanation, ~200 words and the tallest thing on the
  page; the explanations are now `why-i-refuse`. What stays is the three
  claims and a link, because the consent gate states the terms once with
  a tick and never again, and this is the standing version. Deleting it
  would have left the home screen explaining nothing, which is the gap
  the tab was added to fill. `content.test.ts` pins all three claims so a
  later tidy cannot take the panel down to a bare link.
  Measured in the running client: **1,606pt to 1,134pt**, about a 30%
  cut, with a photograph added. The saving is bigger than it looks
  because the Learn card gained a 150pt image band on the way.
- **Martin's five photographs are committed as derived crops, and the
  originals are not.** `scripts/build_learn_images.py` cuts
  `app/assets/learn/*.jpg` (780x390, 2:1, ~45 KB each, 226 KB for five)
  from `docs/design/learn/*.jpg`, which are his frames downscaled to
  2000px.
  **The first set was phone shots and was replaced within the hour.** The
  Canon frames are **6000x4000** against the phone's 3472x4624, and pixel
  count is the smaller half of it: four of the five are **landscape**, so
  a 2:1 card keeps two thirds of the height, where a portrait source
  keeps one third. The crop throws away far less of what was composed.
  Mapping, Martin's call: the Mycena troop on haircap moss is the home
  card, the scarlet elf cups are `why-i-refuse` (a cup fungus is the
  furthest thing in the set from a gilled mushroom, which is the post's
  last section), the *Amanita* with its ring and warts is
  `photographing-a-mushroom`, the waxcaps are `spore-prints` because they
  are the clearest gills anywhere in the set, and two small bonnets in
  moss are `answers-that-mislead-me` -- a little brown mushroom is where
  every one of those three answers is both needed and easy to get wrong.
  **The elf cups nearly got a cleverer justification and it was wrong.**
  *Galerina marginata* -> *Sarcoscypha austriaca* is a real recorded
  confusion and it belongs to **run two**; run five's graph holds eleven
  pairs and the elf cup is not among them. Checked before writing it
  down. Pick a photograph for what it shows. Generated, never hand-cropped -- the `build_icons.py` argument,
  and here the drift would show as one card framed unlike the other
  three.
  **`eval/photos/**` is gitignored and that is why a build step was
  needed at all.** Twenty of his photographs sit there on his machine and
  in a working copy, and the test enforcing the ignore says why: *"a
  photograph must not be committed -- they carry EXIF location."* A card
  image reading from that directory works locally and fails on a fresh
  clone, exactly like `model.onnx`.
  **So every output is written through a fresh `Image`**, which is the
  only reliable strip -- Pillow carries a source's EXIF through a crop,
  and passing no `exif=` argument is not the same as removing it. The
  four sources turned out to carry **NaN** GPS coordinates already, but
  the block, the camera make and the timestamp were all there, and a
  build that strips unconditionally cannot be caught out by the next
  frame somebody adds. `content.test.ts` greps each committed card for
  the `Exif\0\0` marker and requires it absent.
  **The composition rule, not the species, is what ruled frames out:** no
  mushroom held in a hand, which is a picking gesture, and nothing lit as
  a portrait of produce. That is the `AppHeader` note scoped properly --
  it was written about the book cover's cep. All four are in situ.
- **The rule 1 scanner reads comments, and caught its own author.**
  `content.test.ts` matched `\bedible\b` inside the note in
  `LearnScreen.tsx` explaining which photographs were ruled out, which
  had to use the word to say it. Same shape as `masthead.test.ts`
  matching its own explanatory prose. **The comment was reworded rather
  than the scanner narrowed**: skipping comments means parsing TSX to
  find out what is one, and a scanner that knows where a string sits is a
  scanner that can be fooled about where a string sits. The cost is that
  prose in those four files cannot use the words either, which is cheap.
- **The screenshot script showed a clipped line the app does not have.**
  Every front-page capture since the tab bar landed ended
  `...identified only by an` with `app.` cut in half by the tab bar, and
  it had been read as a layout fault to fix. It is the opposite: `fit()`
  grows the viewport to the content's full height, at which point the
  inner container has nothing left to scroll and the bar -- which sits at
  the bottom of the WINDOW -- comes to rest on top of the last element.
  Measured in the running client at a real 390x844 with the list scrolled
  to its end: the line ends at **y=771** and the bar starts at **795**.
  24pt of clearance on a phone. **The capture was the only thing wrong.**
  That is the third trap in that script and the first that works in this
  direction -- the other two hide things that are real, this one invents
  one. `fit()` now measures the bar and adds its height. Worth knowing
  generally: a generated artefact can be wrong in the *pessimistic*
  direction, and a fault that only ever appears in a screenshot should be
  reproduced in the running client before anybody edits a stylesheet.
- **The Learn cards are 4:3, and the shape was the bug rather than the
  crop.** 2026-11-21, Martin: re-crop the Mycena troop, the Amanita and
  the waxcaps *"so you can see the whole mushroom"* -- all three were
  losing their stems off the bottom. No nudge fixes that; a band keeps a
  fixed fraction of its source and the question is whether a mushroom
  fits in it at all. Measured over the five: the four Canon landscape
  frames are 2000x1333, **exactly 3:2**, so a 2:1 card was throwing away
  a quarter of their height and anything 3:2 or taller uses them WHOLE,
  uncropped. The Amanita is the one portrait source and decides the
  rest -- 2:1 keeps 33% of its height, 3:2 keeps 44%, and only **4:3**
  reaches the bottom of the stem at 50%. 4:3 costs the landscape four
  11% of their width, centred, where none of them has anything.
- **There was a SECOND crop nobody had accounted for, in the component.**
  `learnPhoto` was `{width: '100%', height: 150}`. A 342pt-wide card with
  a 150pt box is aspect 2.28 holding a 2.00 asset, so `resizeMode="cover"`
  threw away a further **12% of the asset's height**, centred, on top of
  whatever the build script had already cut. Two crops, and only one of
  them was written down anywhere.
- **`aspectRatio` does not fix it on React Native Web -- it is the
  masthead fault a third time.** The obvious repair is
  `{width: '100%', aspectRatio: 4/3}` so the box always matches the
  asset. Measured in the running client, the element came back
  **340x585**: ratio 0.58, portrait, the asset's **intrinsic pixel
  height** taken as its CSS height with the ratio ignored. Exactly what
  `styles.photo` did to the masthead with its 1200x406, and the lesson is
  now general enough to state as a rule: **on this platform an `<Image>`
  sizes itself from its source unless a real dimension stops it** --
  `width: undefined` does not stop it, and neither does `aspectRatio`.
  The shipped fix is an explicit `height: 256`, which is 4:3 at the 390pt
  reference card width. A 360pt phone's card is 312 and a 430's is 382,
  so `cover` trims about 8% of width at one end and 11% of height at the
  other; the masthead's own note already records that there is no single
  correct aspect, and 390 is the reference.
  **Cost on the front page: 1,159pt to 1,200pt.** Forty-one points for
  whole mushrooms, because the old 150pt band was short only by cropping.
  The broken `aspectRatio` version measured 1,529, which is what made the
  fault visible at all -- it was the page growing 370pt for a 106pt
  change that said the number could not be right.
- **What a mycologist actually has to check is 629 rows, not 1,363, and
  the tiering comes from the lookalike graph rather than from toxicity.**
  2026-11-21, scoping the review so it can be asked for. Counted:
  | tier | | species | rows |
  | --- | --- | ---: | ---: |
  | 1 | DEADLY + SERIOUS | 21 | 96 |
  | 2 | safe halves facing a DEADLY | 84 | 424 |
  | 3 | safe halves facing a SERIOUS | 23 | 109 |
  | 4 | no dangerous neighbour at all | 143 | 734 |
  **Tier 2 is four times tier 1, and leaving it out reviews half a
  safeguard.** A state list is read in both directions: omitting a state a
  DEADLY species shows turns a correct observation into a contradiction and
  pushes the lethal candidate down, and the mirror error on the harmless
  lookalike -- listing a state it does NOT show -- means the answer fails to
  contradict it, so the safe species stays up and the deadly one stays down.
  Both halves gate the same warning.
  Tier 4 is excluded on the project's own rule 1: a species with no
  recorded toxicity renders no hazard line, so an error there cannot change
  a warning -- the worst case is a wrong name with nothing attached.
  **`--merge` exists because handing out a slice is a data-loss hazard.**
  `character_states.py import` is authoritative and wipes any state not in
  the sheet it is given, so feeding a returned 629-row pack to it would
  silently delete the other 734. `review_pack.py --merge` writes back only
  the rows the pack covers, flags any correction that is not one of the
  character's own options, and a test asserts no row it does not cover
  loses its state.
  **Who filled the sheet in, counted rather than assumed:** 1,198 rows
  `Martin Hawkes`, 159 `claude-top250-batch`, 6 `claude-option-widening`.
  `NOT_A_REVIEWER` holds only the two machine tags, so the code counts
  Martin as a reviewer -- which is right for provenance and is NOT what
  `taxonomy_reviewed` means. **Nothing in the file has been checked by a
  mycologist**, which is the whole of the release blocker.
- **`docs/REVIEW.md` is the pack a reviewer is handed and it is badly
  stale.** It opens "covers 57 species", says 205 worksheet rows and names
  8 deadly species; the file holds **271 species, 1,363 rows, 10 DEADLY and
  11 SERIOUS**. Found 2026-11-21 while drafting the approach to a
  mycologist -- the first document an outside expert would read, wrong by a
  factor of five, in the same way and for the same reason as every other
  stale figure in this project: prose written once and never re-derived.
  Regenerate or rewrite it before it goes to anybody.
- **A card shipped SIDEWAYS for a day, and the tag that says so was
  thrown away by a step that was not in the repository.** 2026-11-21.
  Two of the six frames Martin sent carry EXIF **`Orientation: 8`** --
  stored 6000x4000 landscape, meant to be displayed 4000x6000 portrait.
  `Image.open().size` reports what is **stored**, so an ingest that only
  downscales and strips metadata reads the wrong shape, crops against it,
  and bakes a 90-degree rotation in permanently. The scarlet elf cups went
  out that way.
  **Nothing caught it.** Not the build, not the suite, and not me looking
  straight at the rendered card twice -- because **leaf litter has no
  horizon**. A cap-and-stem mushroom would have been obvious at a glance;
  a cup fungus on fallen beech leaves is plausible from any angle. It
  surfaced only because the replacement frame Martin sent read as portrait
  in the conversation while `PIL` reported landscape, and the two numbers
  disagreeing is the whole of the evidence.
  **The deeper fault is that the ingest was shell history.** Turning an
  original into `docs/design/learn/*.jpg` was a few lines typed inline, so
  there was nowhere for the fix to live and no way for anybody else to
  re-run it -- and the originals are 24 MP files on Martin's machine, so a
  fault baked in there is permanent. `build_learn_images.py --ingest
  <name>=<file>` is now that step, `upright()` applies the tag before
  anything else on **both** paths, and `server/tests/test_learn_images.py`
  asserts the call is present, that no direct `Image.open` survives in the
  crop path, and that the two portrait sources are stored portrait --
  confirmed failing on a deliberately un-transposed re-ingest rather than
  assumed to.
  **The rule: apply the orientation tag, then strip metadata, never the
  other way round.** And when a library reports a shape that disagrees
  with what a person sees, the person is right and the tag is why.
- **A comment invented a safety route that has never existed.**
  `AppHeader.tsx` explained giving up the header's emergency button by
  saying Home carries one "and the capture screen's own is pinned
  outside its ScrollView, so it is on screen whatever the user has
  scrolled to". There is no such control. `emergencyRoute.test.ts`
  asserts the capture screen must **not** navigate to Emergency, and
  `grep` finds the route in exactly three files: Home, Consent, Report.
  So the file whose job is to justify dropping one always-on route
  claimed a second one as cover for it. Found 2026-11-21 while checking
  what moving the home button would actually cost -- which is the only
  reason anybody read that sentence closely. **A comment that invents a
  safety route is worse than no comment:** it is what somebody reads
  before deciding they can afford to move another one.
- **A card that wraps its title in a View breaks a text selector.**
  `screenshots.js` tapped `/^Before you start$/`; once the Learn card
  became image + title + standfirst inside one `Pressable`, the control's
  text is the whole card and the anchored regex matched nothing. The
  failure is loud -- the helper dumps every visible control -- but the
  lesson is that **an end-anchored selector asserts a layout**, not a
  label. Start-anchored now.
- **The screenshot set never contained the logo.** Martin, 2026-11-08:
  "include the actual logo which isn't actually white". He was right and
  the distinction is exact -- the masthead shows the *mark* as a cream
  silhouette floating on a photograph with no ground under it, and the
  **logo** is that mark on a moss plate. Eight app screens showed the
  first and never the second. `scripts/icon_sheet.py` composes
  `docs/screenshots/00-app-icon.png` from `app/assets/`, and it is page
  one of the PDF.
  **The Android crop was wrong on the first attempt**, at 66/108. The
  launcher reserves the outer 18dp a side and inscribes the mask in the
  central **72dp**; 66dp is the *safe zone*, the circle whose contents
  survive whichever mask a launcher picks, which is a constraint on the
  artwork rather than the viewport. Cropping to it drew the mark larger
  than any phone shows it.
  **The mark fills 87% of the Android tile against 62% of the iOS one,
  and that is correct.** A circle has less area than the square it is cut
  from, so content has to be larger inside it to carry the same weight.
  It is the same fact as the entry below, read from the other end: 0.58 of
  a 108dp canvas is 62.6dp of ink, which sits inside both the 72dp
  viewport and the 66dp safe circle.
- **The Android foreground is drawn smaller than the iOS icon on purpose.**
  An adaptive icon is 108dp of which the central 72dp is visible and only a
  66dp circle is guaranteed, because the launcher picks the mask. Content
  sits inside about 58% of the canvas against the iOS composition's 62%. It
  looks undersized in a file browser and correct on a phone.
- **The mark is not centred in its own viewBox**, and composing icons
  without checking that is how everything ends up hanging low on every
  platform at once. Its ink box centres at (257, 288) against a canvas
  centre of (256, 256) -- 32 units low. `build_icons.py` measures the box in
  a browser, adds half a stroke on each side because `getBBox` ignores
  stroke, and recentres.
- **A comparison sheet lies about small sizes, and it fooled me.** Every
  logo sheet is screenshotted at deviceScaleFactor 2 or 3, so a tile
  labelled "29" is really 58 or 87 device pixels -- flattered four to nine
  times in area. On that evidence I reported that the round-five outline
  clogged at 29 px and spent a round rescuing it. It does not clog, and the
  rescue (merging cap and stem into one path) was a regression that removed
  the cap's full-width underside and turned the mushroom into a tree.
  `python docs/logo/truepx.py <mark>...` renders at one device pixel per CSS
  pixel and magnifies with nearest-neighbour. **Judge any small size with
  that, never with a sheet.**
- **The palette was reviewed on 2026-10-27 and deliberately not changed.**
  Martin liked **A (current, shipping)** and **B (deep chrome)** and chose
  to leave `theme.ts` alone for now, so `scripts/palette_variants.py` is a
  shortlist rather than a proposal. B is the one to reach for: same paper,
  but the header band is painted with solid `canopy` and cream on it rather
  than the pale `canopySurface` tint. Applying it is a `theme.ts` edit plus
  the header's ground, and the variants script scores any change against
  the real rules first -- `python scripts/palette_variants.py` then
  `python scripts/palette_sheet.py`.
- **Darkening `canopy` alone changes almost nothing a user sees.** The band
  on screen is `canopySurface`, the pale tint; `canopy` is a rule and
  divider colour. The first comparison sheet rendered the current palette
  and the "darker greens" one as near-identical and I read that as a result
  rather than a bug. Any future "make it greener" asks which of the two it
  means.
- **Inverting to a dark palette re-creates the October emphasis bug by
  itself.** On paper, heavier means darker; on a dark ground it means
  *lighter*. A deadly red of `#ff9a92` scores 7.86 against the dark surface
  while a toxic amber scores 9.11, so the TOXIC row draws heavier than the
  DEADLY one — exactly the failure `theme.test.ts` was written for. It only
  passes once `danger` becomes the palest thing on the screen (`#ffb3ab`, a
  pale pink). That is the cost of a dark theme here, not a detail to tune.
- **The green hue test has a blind spot at the dark end, and it is not
  fixed.** It flags `g > r + 12 && g > b + 12`, but channel gaps shrink with
  luminance: a near-black forest green such as `#121a10` reads `g-r=8` and
  is **not** flagged. So the rule catches a mid green and misses the one
  that would make green the ground of the whole app, which is precisely
  what `POSITIONING.md` barred. Left alone because nothing currently depends
  on changing it — but a dark-green ground would pass the letter of the rule
  and break its point, so **judge that by eye, not by the test**.
- **The connection pool was ten against sixteen workers, and the cost was
  the log rather than the data.** First real dataset build, 2026-10-27:
  thousands of "Connection pool is full, discarding connection" from
  urllib3. `_session()` returned a bare `requests.Session()`, which carries
  urllib3's default pool of 10, while `fetch_images` runs 16 threads against
  that one shared session. Nothing was lost -- a discarded *connection* is
  not a discarded *request*, the download just opened a fresh socket -- so
  the real price was a TLS handshake per image and **a log too noisy to find
  a real warning in**. That second one is what made it worth fixing: the
  error this build must never swallow is a species that lost every image,
  and six species source from arbitrary hosts where exactly that happens.
  `_session(pool_size=...)` now mounts an adapter on both schemes, and
  `fetch_images` passes its own `workers`. A test asserts that coupling by
  reading the source, because a pool that stops tracking the worker count
  re-creates the bug the moment either is tuned.
- **Count the file before quoting a number from these notes.** As of
  2026-10-29 the taxonomy holds **271** species — 179 `NO_RECORDED_TOXICITY`,
  71 `TOXIC`, 11 `SERIOUS`, 10 `DEADLY`. It held 244 on 2026-10-27; the
  batch of 27 is the whole of the difference, and **no DEADLY or SERIOUS
  species was added**, which is why those two counts have not moved. Several entries above said 247 and
  one said eleven DEADLY; both were stale, and the derived figures around
  them had drifted with them. The counts moved when a species was dropped
  during the October character review (245 → 244 at `b65480c`) and nobody
  re-read the prose. `python -c "import json; print(len(json.load(open(
  'data/taxonomy.seed.json'))['species']))"` settles it in a second.
- **The config carried two data paths that wanted different working
  directories.** `manifest: data/processed/manifest.parquet` resolved
  against the repo root while `taxonomy: ../data/taxonomy.seed.json`
  resolved against `ml/`, so no single cwd satisfied both — and
  `build_dataset.py` ends by printing "Next: python -m fungi_ml.train
  --config configs/default.yaml", which only finds its config from `ml/`,
  where the manifest does not exist. The documented next command therefore
  failed from every directory, **two hours into a paid run**. Every `data:`
  entry now resolves through `train._data_path` against the repo root;
  `output.dir` deliberately does not, so `runs/baseline` keeps landing in
  `ml/runs/baseline` where the run-book's later steps look for it.
- **`torch.from_numpy` on an Arrow-backed array warns once per sample.**
  Martin's first real training log, 2026-10-27, was unreadable: pandas
  `to_numpy()` handed `FungiDataset` a **read-only** array, and
  `torch.from_numpy` warns about every read-only buffer it is given --
  ~75,000 times an epoch, ~2.2 million times over thirty, with the thirty
  `epoch` lines buried somewhere inside. Same family as the `.unique()`
  gotcha: pandas backed by Arrow returns arrays that do not behave like the
  numpy ones the caller assumes. `dataset.py` now `.copy()`s **once at
  construction**; a copy inside `__getitem__` silences the warning just as
  well and adds an allocation per sample, which is the version that looks
  like a fix and is a slow leak. A test pins which one.
- **The first real run measured 354 s per epoch on a 4090**, so thirty
  epochs is about **3 hours**, not the 4.6 estimated from an assumed
  140 img/s. The real figure is nearer 210. `scripts/gpu_cost.py
  --img-per-sec 210` reprices the exercise; it comes out under £5.
- **Batch size 32 uses 8.5 GB of a 4090's 24 GB**, measured mid-run at 100%
  utilisation and 418 W -- so the card is working rather than starved, and
  two thirds of its memory sits idle. That observation was read once as
  "64 is free speed", which is how runs two and three got batch 64 and the
  coverage collapse that came with it. Read it the other way instead:
  **the 24 GB is headroom, not a requirement, and no 4090 free is not a
  blocker.** Anything from 16 GB up trains this. The A40 is the first
  alternative to reach for -- run two ran on one at $0.60/hr, cheaper than
  the 4090 and already proven on this code -- and the run-book now carries
  the list. What changes on another card is the epoch time, which is what
  the one-epoch timing step exists to measure.
## The first real training run, 2026-10-27

Curve in `docs/runs/2026-10-27-baseline.csv`. 244 species, 93,534 images,
ViT-B/16 at 384 px, 30 epochs, 354 s each on a 4090.

- **Accuracy settles at epoch 4 and never moves again.** Across epochs 4-29
  top-1 spans 0.8749 to 0.8841 -- **0.92 of a percentage point**.
- **Risk nearly doubles over the same stretch**, 1.665 to 3.113. Best is
  **epoch 5 at 1.665**, matched at epoch 8 (1.684), then twelve epochs of
  steady deterioration before a partial recovery to 2.854 at the end.
- **Shipping the final epoch would have been 71% more dangerous for 0.40 of
  a point LESS accuracy.** Rule 6 is not a style preference; it earned its
  keep on the first run, visibly.

**The mechanism matters more than the numbers.** Validation risk reads the
*argmax* only -- confidence does not enter it. So with accuracy flat, the
same ~12% of errors are simply landing differently. What the extra epochs
buy is the conversion of "uncertain, spread across the genus" into
"confidently the common one", and when the truth is a rare deadly species
and the common neighbour is harmless, that is the 1000x cell of the risk
matrix. The model does not make more mistakes with training. It makes the
same number of far worse ones.

**Risk is noisy epoch to epoch** -- 1.665, 1.975, 1.809, 1.684 across 5-8 --
so the single lowest epoch is partly luck. Read it as "minimised around
epochs 5-8 at roughly 1.7" rather than trusting the argmin.

**What run two should change.** Train about ten epochs rather than thirty:
same result, a third of the time and cost. And look hard at regularisation
before reaching for `risk_strength`, because `mixup_alpha` and
`cutmix_alpha` are declared `0.0` and `losses.SoftTargetRiskLoss` is
written and **called by nothing** -- a strong regulariser, already in the
repo, dormant, aimed squarely at the overfitting this curve shows.
- **The 4090 billed $0.90/hr, not the $0.34 every pricing roundup quotes.**
  Martin's pod, EUR-IS-2, 2026-10-27 -- a different tier or region, nearly
  three times the advertised Community rate `scripts/gpu_cost.py` was
  defaulting to. He was quoted about £1 for the evening and spent nearer
  £6. The default is now what was actually billed, because an estimate that
  comes in under the bill is worse than no estimate: it is the one people
  act on. **Read the hourly rate off the pod card before deploying** and
  pass `--usd-per-hour` if it differs.
- **A pod without a volume disk loses everything on stop, not just on
  terminate.** The run-book says to mount 60 GB at `/workspace`; if that
  field is missed at deploy time, `/workspace` is an ordinary directory on
  the ephemeral container disk and RunPod warns "all data will be lost" when
  you try to stop. There is then no cheap pause -- it is keep paying the
  full hourly rate or lose the dataset. Nothing irreplaceable was lost here
  because `model.onnx` and the text artefacts were already down, but the
  16 GB of images and `best.pt` went with the pod.
- **A dangerous confusion count measures the *model*; the app is model plus
  safety layer, and until 2026-10-28 nothing measured the join.** Asked what
  the app would actually show for the first run's worst confusion --
  *Galerina marginata* called *Crepidotus cesatii* at 0.850 -- neither
  `report.json` nor the model card could answer, because `dangerous_confusions`
  recorded `count` and `max_confidence` and not **the deadly probability
  mass**, which is the only number that decides. `safety.py` warns whenever
  the deadly species hold `dangerous_mass_threshold` (2%) between them, at
  **any rank** (`deadly_probability_mass` sums the whole distribution; only
  `straddles_dangerous_pair` is limited to the top five). Simulated through
  the real `SafetyLayer` at the fitted 0.69: Galerina at 0.020 shows the full
  lethal warning beside the species verdict even from rank 6; at 0.019 it
  shows **nothing** -- a harmless name, and because rule 1 renders nothing
  for `NO_RECORDED_TOXICITY`, no hazard line either. So a confusion where the
  deadly species kept 30% and one where it kept 0.4% were tallying
  identically, and the metric that gates release was blind to the layer that
  does the protecting. `dangerous_confusions` now records `silent`,
  `min_deadly_mass` and `max_deadly_mass`, sorts **silent first**, and the
  report carries `silent_dangerous_confusion_count` / `_rate`. The card
  states the split in prose and in the table, because present in
  `report.json` is not the same as visible to a reviewer.
- **The 2% is duplicated between `evaluate.py` and `safety.py`, and the test
  reads the source.** `ml/` and `server/` are separate packages with no
  import path between them, so `DEADLY_MASS_THRESHOLD` is a copy;
  `ml/tests/test_evaluate.py` greps `safety.py` for the default rather than
  importing it, because a test that cannot run is not a guard. If the
  warning trigger moves and the copy does not, the card reports silence
  against a line the app no longer uses.
- **Read the silent count before the dangerous-confusion count.** Both are
  in the report. The first is how many people the model would have reached;
  the second includes the ones the app caught anyway, which are worth fixing
  and are not the release question.
- **`report.json` could never have answered it, and that is the real
  finding.** Asked for the first run's silent count, the obvious move was to
  get `report.json` off Martin's machine. It does not contain the answer and
  never did: the deadly probability mass was computed inside `evaluate()`,
  used for the ranking, and **discarded**. Nothing wrote the predictions.
  So the question needed the test images and `best.pt` — and both went with
  the pod. **Run one's silent count is not recoverable.** It gets measured
  on run two, natively, because the measurement now exists.
- **`make_model_card.py --probs-out` is the fix, and it is not optional in
  practice.** ~4 MB of float16 for 9,000 images × 244 species, plus labels,
  classes, split and the temperature applied. Every later "what would the
  app have shown" question is then answerable with no GPU, no dataset and no
  pod. A summary cannot be re-interrogated; a recording can. Same argument
  as `docs/walkthrough.html` being a recording rather than a
  reimplementation.
- **The script now gates on the silent count SEPARATELY from the total.**
  `--max-silent-dangerous-confusions`, default 0. Run one had 10 dangerous
  confusions against SAFETY.md's required zero, so passing a pipeline means
  raising the total — and one dial governing both would have let a raise
  that admits nine caught-by-the-safety-layer confusions admit a silent one
  in the same breath. The summary prints both, silent second and labelled.
- **`manifest.parquet` is the one artefact of a training run that cannot be
  regenerated, and it was the one not kept.** The run-book listed it under
  what to take off the box but not under what to commit, and `*.parquet` is
  gitignored, so there was nowhere for it to go. It went with the pod.
  Rebuildable is not reproducible: GBIF moves, so rebuilding months later
  gives a *different* dataset and `prepare` gives a different split at the
  same seed — which retrospectively made `check_splits.py`'s clean bill of
  health unverifiable and run two incomparable to run one.
  `prepare` now always writes `data/processed/splits.csv.gz`: five columns
  (`species_key`, `observation_id`, `image_url`, `path`, `split`), ~3 MB,
  committed. It is exactly what `check_splits.py` reads, and that script
  falls back to it when the parquet is absent, so the leak checks still run
  from a fresh clone. The parquet is still worth taking; it will never be
  committable.
- **A gitignore rule ending in `/` makes every negation under it dead, and
  this project has now been bitten three times.** `ml/runs/` swallowed
  MODEL_CARD.md and report.json while the pod billed; `data/processed/`
  would have swallowed `splits.csv.gz`; `ml/runs/**` without a negation
  would have swallowed `predictions.npz` that the run-book tells you to
  commit. The failure is silent in the worst way — `git add <path>` exits
  **0** having added nothing. Both directories now use `**` plus explicit
  negations, and `test_the_split_record_is_not_gitignored` shells out to
  `git check-ignore` to assert the kept files are kept and `best.pt`,
  `model.onnx` and the parquet are still ignored. **Check `git status` lists
  them before committing after a run.**
- **Wiring the trained model is a file copy, and that is also what made the
  launcher lie.** `server/app/config.py` points `model_path` at
  `ml/runs/baseline/model.onnx` and `main.py` picks `OnnxBackend` when it
  exists, so dropping `model.onnx`, `labels.json` and `calibration.json`
  into that directory is the whole of it — no code change, no flag, and
  `/health` flips `model_loaded` and `calibrated` by itself. But
  `scripts/try_it.py` printed "the classifier is a stub, so whatever it
  names is meaningless" **unconditionally**, which is true of the stub and
  is dangerous advice about a trained model: it tells the reader to
  disregard a real identification of something that might be lethal. The
  one step that turns the stub into the real thing was the step that turned
  the instructions into a lie. `closing_advice(health)` is now a pure
  function of what `/health` reported, `server/tests/test_try_it.py` pins
  all three states, and rule 1 is asserted over the launcher's text as well
  — the same omission that left a soft edibility verdict in `disclaimer.py`
  through the September purge, because a test that scans what `assess`
  returns never reads what a script prints.
- **`labels.json` is the only thing that turns the model's answer into a
  name, and two places were willing to invent one.** A classifier outputs an
  *index*. `main.py` fell back to `sorted(taxonomy.species)` whenever
  `labels.json` was absent -- correct for the stub, whose names are
  meaningless by construction, and a **guess** for a trained model. The
  checkpoint's order is `sorted(species that survived --min-images)`; the
  taxonomy's is `sorted(all 244)`. They coincide only while nothing was
  filtered out, which is true of run one by luck, and the moment one species
  is dropped every class after the gap is named as its neighbour -- confident
  output, plausible names, nothing downstream able to notice, and a DEADLY
  species potentially served under a harmless one. Same shape as the GBIF
  genus-key gotcha. It surfaced the day a trained model first had to be
  installed by copying three files into a directory by hand: two of three is
  a silent relabelling. `main.py` now **refuses to start** when a model
  exists and `labels.json` does not, and `OnnxBackend` compares the graph's
  output width against `len(classes)` and refuses a mismatch -- reporting
  "unknown" rather than passing when the dimension is symbolic, because an
  unverifiable check must not read as a passed one.
  `server/tests/test_label_space.py` exports a real tiny ONNX model and
  pins both refusals, plus that the stub's fallback survives (removing it
  breaks every fresh clone and every CI job).
- **Installing the trained model is a three-file copy into the run's own
  directory**: `model.onnx`, `labels.json`, `calibration.json`.
  `config.py` has a single `RUN` constant naming which run is served --
  `ml/runs/run4-b32` since 2026-10-29 -- and `main.py` selects
  `OnnxBackend` when the file exists, so there is no code change and no
  flag beyond repointing that one line. It runs on CPU at a second or two
  per photograph; no GPU and no pod.
  **It is the run's own directory rather than a generic `baseline/` for
  two reasons.** The run's committed evidence already lives there, so the
  served model sits with the numbers that justify serving it and only
  `model.onnx` has to be moved. And the confusion graph records the run it
  was built from, so matching directories makes that check line up instead
  of needing the graph regenerated against a path no run ever wrote.
  `baseline` also cost an hour on 2026-10-28, when four runs' artefacts
  were looked for in a directory holding the second one's.
- **A browser renames a second download, and the server then serves the
  stub from a directory that looks right.** 2026-10-29, the first real
  installation: `model (2).onnx`, 337 MB, sitting beside the `model.onnx`
  the server was looking for. `model_path.exists()` was false, the stub
  backend took over, and the app ran for an hour producing deterministic
  fakes -- including an *Agaricus xanthodermus* result I analysed at length
  before noticing. Every visible sign was healthy: the app loaded, it
  returned verdicts, the run directory held nine files.
  The one honest signal was the disclaimer's own line, *"This model has not
  been calibrated"* -- and it was only there because `calibrated` had been
  coupled to `model_path.exists()` the same morning. Before that change the
  failure would have had **no symptom at all**.
  `_near_misses` now logs an ERROR naming any `*.onnx` in the run directory
  that is not the file being loaded. It never loads one: the operator said
  which file to serve, and a directory scan that decides otherwise is the
  `labels.json` fault in a new place. Two tests, one for each half.
- **`docs/WINDOWS-START.md` is the from-nothing route, and the trick in it is
  the File Explorer address bar.** Typing `powershell` over the path opens a
  terminal already in that folder, which removes `cd` from a guide written
  for someone who has never opened a terminal. The other two traps it names
  are the Python installer's "Add python.exe to PATH" checkbox (missing it
  is the `python is not recognised` everyone hits) and browsing a .zip
  instead of extracting it, which fails later as permission errors. Getting
  the code is a **Download ZIP**, not a clone: git is one more thing to
  install and explain, and GitHub Desktop is offered for anyone who will do
  it twice.
- **The 16 GB that died with the pod is rebuildable, and the run-book's
  advice about it was inverted by the real hourly rate.** Nothing
  irreplaceable went: `build_dataset.py` re-derives the images from the
  taxonomy and GBIF, and `model.onnx` plus the text artefacts were already
  down. What is gone for good is the *particular* dataset — GBIF moves, so a
  rebuild is a different 93,000 images and a different split, which is why
  `splits.csv.gz` now exists. Cost to rebuild: 2–3 hours, **network-bound,
  no GPU involved**.
  That is the part the run-book had backwards. It said building on a cheap
  CPU box was "optional tidiness rather than real saving", reasoning that at
  $0.34/hr two idle hours cost 70p. At the **$0.90/hr actually billed**, and
  with training down from 30 epochs to 10 (~1 hour), the download costs
  **more than the training run it precedes** — $2.50 against $1.32.
  `gpu_cost.py` now prints which hours need a 4090 at all and what the split
  saves; step 5 of the run-book says to build the dataset on a CPU pod
  against a RunPod **network volume** and attach that volume to the GPU pod
  for the training hour.
- **That note said `default.yaml` still says 30 epochs. It says 10, and had
  for days** -- the stale half of a pair written to stop a pair going stale.
  `gpu_cost.py` and the config agree at 10. `--epochs` prices any other
  number.
- **The committed config was run TWO's, and run two is the worst of the
  four.** Found 2026-10-30, with Martin about to deploy: `batch_size: 64`,
  `mixup_alpha: 0.2`, `cutmix_alpha: 1.0` -- the exact settings that cost
  0.66 of test risk and put the risk minimum on epoch 1, which crushed
  coverage to 69.5%. Runs three and four changed those on the box and
  nothing wrote the winners back, so the file quietly reverted to the
  regression every time anybody read it. It is now run four's: **batch 32,
  no mixing, `dir: runs/run5`**, each with the measurement in the comment
  rather than the reasoning that produced the wrong value.
  The general fault is worth more than this instance: **a parameter changed
  on a rented box dies with the box.** If a run's settings are worth
  keeping, they belong in the config before the next deploy, not in
  somebody's memory of what they typed at 2am.
- **The labels.json refusal fired on the real thing, one day after it was
  written.** 2026-10-28: Martin copied `model.onnx` onto his laptop without
  `labels.json`, and the server refused to start instead of naming 244
  species off a derived order. The file had never been committed -- the
  run-book's step 9 listed it, the token was unresolved at the time, and the
  pod that held it has been destroyed. That is the exact scenario the
  fallback used to paper over.
- **`scripts/recover_labels.py` rebuilds it only where the model proves the
  order.** It performs the same derivation the fallback did and then
  *checks* it: `build_label_map` orders classes as `sorted(species that
  survived --min-images)`, so the derived order is right **iff** nothing was
  filtered out -- and the ONNX graph states its own output width. Width ==
  taxonomy size means nothing was dropped and the two sorted lists are the
  same list; anything else means species went, which ones is recorded only
  in the manifest, and the script refuses with no "probably fine" branch. It
  also refuses to overwrite an existing `labels.json`, because a derivation
  must not replace the thing it stands in for. Run one is recoverable
  because all 244 cleared the filter; a run with a stricter `--min-images`
  will not be. **Commit the real one next time.**
- **"Look in .try_it_api.log for why" was not help, and the failure proved
  it.** The launcher pointed at a dotfile and asked someone who has never
  opened a terminal to read it, at the moment they had no working tools and
  no reason to trust what had just failed. `tail()` now prints the last 20
  lines, prefixed with `|` so they read as quoted output rather than as the
  launcher's own words, and says so plainly when the log is empty or missing
  -- a process that wrote nothing died differently from one that wrote a
  traceback, and the failure path must not itself fail.
- **And then the check reassured past its own warning.** 2026-11-08,
  with Martin asking whether he could terminate his pods:
  `finish_run.py` printed `model.onnx  MISSING` in the LARGE table and
  then, four lines later, **"Everything is here and git will take all of
  it. Safe to stop."** `large_missing` did not exist -- the table was
  printed for a human to read and the return code was computed from the
  small files alone. The one artefact the server actually loads could be
  absent and the script still said stop the pod.
  That is the `frdbi_gap.py` fault, inside the script written to stop step
  9 being a list nobody checks, found on the one question it exists to
  answer. A warning scrolls off; the verdict is what gets acted on. The
  LARGE rows now block the exit code, and the refusal says a fresh clone
  always looks like this -- these are never committed -- so run it **on
  the pod**, where the files are.
  The fixture is the other half: it created only the seven small files, so
  `test_a_complete_run_passes_and_says_it_is_safe_to_stop` was asserting
  that an incomplete run is safe to stop. A "complete run" that is missing
  the file the server loads is not one.
- **Step 9 was a list, and a list is not a check.** The run-book named the
  seven small artefacts to commit and the three large ones to transfer, and
  it depended on somebody reading it at the end of a long day, on a machine
  billing by the hour, with the interesting part already over. It did not
  survive that. `calibration.json` was never taken off the first real run
  and **cannot be reconstructed** -- temperature scaling is fitted on the
  validation split, so remaking it needs the images and the checkpoint, and
  both went with the pod. The app runs at `calibrated=False` as a result:
  temperature 1.0 instead of 0.8177, naming threshold 0.80 instead of the
  fitted 0.69, and `ood.py` back on the weak top-1 rule. A few hundred
  kilobytes. `scripts/finish_run.py` now reports every artefact as present
  or missing, asks **git itself** whether each small one is ignored, prints
  the `git add` and `runpodctl send` lines ready to paste, and exits
  non-zero while anything is missing -- at the one moment it is still
  fixable. It changes nothing; it is step 9's first command.
- **`calibrated=False` is not neutral, and it fails in the cautious
  direction.** The model measured under-confident, so the fitted T=0.8177
  *sharpens*; without it probabilities stay flat, fewer candidates clear the
  threshold and the app declines more often than the model warrants. That is
  the right way round for a failure and it is still a failure: rule 4 means
  the app says every percentage is uncalibrated rather than presenting it as
  confidence, and the disclaimer's conditional statements re-ask by
  construction because the terms genuinely changed.

## Run two's changes, 2026-10-28 (not yet run)

- **Mixup and CutMix are WIRED and ON.** `ml/fungi_ml/mixup.py`; `Mixer`
  runs on the batch and `losses.SoftTargetRiskLoss` takes over whenever
  either alpha is above zero, so 0.0/0.0 still trains exactly as run one
  did. They are aimed at the first run's specific finding -- accuracy flat
  from epoch 4 to 29 while risk nearly doubled, the model converting
  "uncertain, spread across the genus" into "confidently the common one".
  Mixup trains flatter distributions on inputs between classes, which is
  the opposite transformation, so it beats raising `risk_strength`: it
  attacks the failure rather than pricing it higher afterwards.
- **Everything gets mixed, deadly species included.** Excluding them is
  superficially attractive and would apply *less* regularisation to exactly
  the classes whose overconfidence costs most. The risk weighting handles
  the consequence; the mixer does not also make policy.
- **Mixing dilutes the risk multiplier by about a tenth, not a half.**
  `soft_targets @ risk` means a half death cap carries half the cost -- 500
  rather than 1000 -- but the multiplier is
  `1 + strength * log1p(expected_risk)` and log1p compresses: 6.22 against
  6.91. A test pins the figure, because a dilution of the one mechanism
  this project is built on is worth knowing the size of.
- **The mixer draws its permutation from its OWN generator**, not
  `torch.randperm`. Drawn from the global torch RNG the pairing would move
  with every unrelated change to how many random numbers the rest of the
  loop consumed, so `seed: 1337` would not reproduce a run's mixing -- the
  one way nobody checks. Self-pairing is normal and means that example was
  simply not mixed.
- **`epochs: 10` and `batch_size: 64`.** Risk was minimised around epochs
  5-8 and deteriorated to 3.113 by 29 while top-1 moved 0.92 of a point;
  32 used 8.5 GB of a 4090's 24 at full utilisation.
- **`DECLARED_BUT_UNREAD` in `test_config.py` is now EMPTY**, and the test
  that guarded the alphas is unconditional. It used to read `if not wired:`
  and assert they were 0.0 -- so wiring them up made it pass **vacuously**
  rather than fail. A guard that silently stops guarding is the exact
  failure that file exists to catch.
- **The temperature fit had no bounds, and a degenerate fit serves
  p=1.000.** Log-space stops LBFGS going negative; nothing stopped it
  walking to zero, and `fit` logged whatever it reached for the caller to
  write into `calibration.json`. `logits / 0` is infinite, softmax
  collapses to one-hot, and the app then reports **total confidence on
  anything, including noise** -- rule 4 broken by the calibrator itself.
  Found by the rehearsal, which served `p=1.000` on random pixels at
  T=0.0000. `fit` now refuses outside [0.05, 10] and refuses earlier and by
  name when the split has **no errors at all**: with nothing wrong there is
  no over- or under-confidence to measure, NLL falls without limit as the
  temperature drops, and the optimiser is going where the objective
  genuinely leads. Not a synthetic-data curiosity -- a mixup-trained model
  is more under-confident than run one's 0.8177, so run two's fit moves
  toward this corner.
- **The smoke test rehearsed the path that was not changing.** It hardcoded
  `mixup_alpha: 0.0` while `default.yaml` was about to turn mixing on, so
  the `Mixer`/`SoftTargetRiskLoss` path would have met real data two hours
  into a paid run -- the one thing that script exists to prevent. It now
  reads the real config's mixing keys, and catches `DegenerateTemperature`
  and names it rather than writing a degenerate temperature, which is how
  this went unnoticed before. `PIPELINE OK` with
  `temperature: refused -- no errors on the split` is the correct outcome
  on noise.
- **The *Lepiota* problem is supply, not quota, and measuring it changed the
  plan.** *L. brunneoincarnata* (DEADLY) reached 47.1% recall on run one off
  165 images from 74 observations, which reads like a quota to raise. It is
  not: measured on GBIF 2026-10-28, iNaturalist holds **74** occurrences with
  images for it, full stop, against a `--target` of 400. Raising the target
  does nothing. The whole world, every source, is 189.
  | | iNat | Danish atlas | any source |
  | --- | ---: | ---: | ---: |
  | *L. brunneoincarnata* | 74 | +29 (1.4x) | 189 (2.6x) |
  | *L. subincarnata* | 258 | +125 (1.5x) | 603 (2.3x) |
  `any` is the bigger number and the wrong trade: it drops the determination
  standard entirely, on a genus where misidentification is routine and the
  label is lethal. The Danish atlas is 1.4x **with** a published standard, so
  both species now carry `image_source: ["inaturalist", "danish_atlas"]`.
- **`image_source` may be a list, drawn in order until the target is met.**
  `SpeciesQuota.extra_sources` plus `all_sources`; `_collect_from_source` was
  extracted from `build_manifest` so the paging can run per dataset. The
  target and `max_images_per_observation` are **shared across sources** and
  do not reset -- the target counts images for the species and the cap counts
  photographs of one fruiting body, so resetting either would quietly double
  both. That is the failure that looks like a bigger dataset and is label
  noise; a test pins it by giving one observation id six media in each of two
  datasets and asserting four images survive, not eight. A repeated source is
  refused, because re-paging one dataset adds nothing while reading in the
  taxonomy as though it widened the supply.
- **Seven of the eight dangerous confusions have NO lookalike edge, and that
  is the finding to act on.** Checked against the taxonomy on 2026-10-28:
  only *L. brunneoincarnata* -> *Macrolepiota procera* is a registered pair.
  *Galerina marginata* -> *Crepidotus cesatii* at 0.850 is not, nor
  *A. virosa* -> *A. citrina*, nor any of the *Lepiota* -> *Agaricus
  sylvaticus* / *Clavulinopsis* / *Fuscoporia* errors.
  The reason is structural rather than an oversight: `lookalikes` encodes
  **what humans confuse in the field**, taken from field guides, and a
  classifier confuses different things. Nobody picks a *Crepidotus* thinking
  it is a funeral bell; a network looking at a small brown thing on wood
  does. So `straddles_dangerous_pair` is blind on 7 of 8 real failures, and
  the entire protection on those is `deadly_probability_mass >= 2%` -- which
  is exactly the `silent` metric added this morning. The two findings are the
  same finding from different ends.
  **Do not fix this by adding the edges.** `lookalikes` is a mycological
  claim that a reviewer will read and the ebook renders; writing a model
  artefact into it makes the data wrong in the one place it is meant to be
  right, and every new dangerous edge needs both halves described or
  `evidence_audit.py`'s "nothing is stranded" guarantee breaks. If the safety
  layer should know about empirical confusions, that is a **second graph**,
  built from `predictions.npz`, and a decision for Martin.
- **The second graph exists: `data/model-confusions.json`.** Built by
  `scripts/confusion_graph.py` from a run's `predictions.npz`, loaded by
  `server/app/confusions.py`, and unioned into `straddles_dangerous_pair`
  alongside the taxonomy's field lookalikes. Run one's worst confusion --
  *Galerina marginata* called *Crepidotus cesatii* at 0.850 -- now produces
  `dangerous_group` instead of a confident name.
  Four properties it is built to keep.
  **It is not mycology and never says it is.** The pair detail branches:
  "These are confused with each other in the field" stays for a taxonomy
  pair and is replaced for an empirical one with "I have mistaken one for
  the other before on photographs like this -- they are not lookalikes, I am
  simply unreliable here." Saying the first about *Crepidotus* and a funeral
  bell would teach a resemblance that does not exist, which is the opposite
  of the point. A test pins both wordings.
  **It belongs to ONE checkpoint.** `load` compares the graph's
  `checkpoint` against the model being served and ignores a mismatch
  loudly, because a stale graph refuses pairs this model does not confuse
  while missing the ones it does -- and would read in `/health` as though
  the protection were live. Compared on the **run directory**, so `best.pt`
  and the `model.onnx` exported from it are one model.
  **That line used to say "compared on file name", and the code did exactly
  that -- which makes `best.pt` and `model.onnx` maximally different.** The
  graph is generated from the checkpoint and the server is handed the
  export, so the first real installation would have had its graph rejected
  and all five pairs withdrawn, logged as though a stale graph had been
  caught. The test meant to pin it passed because it compared `model.onnx`
  against `model.onnx`. Found 2026-10-29 by running the comparison the
  install would actually make, before making it.
  **Absent and empty are different claims.** `ConfusionGraph.loaded` is
  separate from `len(pairs)`, and `/health` reports `confusions_loaded` and
  `confusion_pairs` separately. A model with no dangerous confusions is a
  result; a graph nobody generated is an absence, and collapsing them would
  let the second read as a clean bill of health.
  **A single error does not become a permanent refusal.** `--min-count 2`,
  or once if the deadly species held `--min-mass 0.10`. One misclassification
  in nine thousand must not stop the app ever naming a species again.
  The disclaimer deliberately does **not** mention it: its version is a hash
  of its own text, so adding a line would restate every stored consent for
  an internal detail the user was never told.

## Run two, 2026-10-28: mixup made it MORE dangerous, for no accuracy gain

Curve in `docs/runs/2026-10-28-mixup.csv`. Same 244 species, 93,622 images
(rebuilt), ViT-B/16 at 384 px, **10 epochs, batch 64, mixup 0.2 / cutmix 1.0
at p=0.5**, 551 s an epoch on an **A40 at $0.60/hr**.

**Accuracy is the same and risk is not.** Epoch by epoch against run one,
top-1 is within half a point throughout and ahead from epoch 5 (0.8843 vs
0.8789, ending 0.8900 vs 0.8838). Risk oscillates around **1.8 in run one
and 3.0 in run two** -- about a **65% rise, with no accuracy cost at all**.
Mixup did not make the model worse at identifying mushrooms. It made the
same number of mistakes land in worse cells of the risk matrix, which is
precisely the failure run one was diagnosed with and precisely what this
change was supposed to fix.

**The shipped 80.1% was a SELECTION consequence, not a capability one.**
Rule 6 picks the lowest-risk epoch; run two's risk never trended down, so
the argmin landed on **epoch 1** (top-1 0.8046) and dragged every reported
number with it. Epoch 8 reached 0.8903. Read run two's model card knowing
the card describes epoch 1.

Test split: top-1 80.1%, top-5 94.9%, genus 85.2%, risk-weighted error
2.0745 against run one's 1.3876.

- **My explanation for it is wrong, and the measurement says so.** I argued
  mixing dilutes the risk multiplier because `soft_targets @ risk` halves a
  death cap's cost, and measured ~10% from log1p compression. Re-measured
  under run two's actual settings -- sampling lambda from the real Beta
  mixtures, mix_prob 0.5, partner almost always harmless -- the mean
  multiplier falls from 7.909 to 7.182: **9.2%**, matching this morning's
  figure. A 9% dilution cannot produce a 65% rise in risk. **The mechanism
  is unexplained.** Possibilities not yet separated: smoother decision
  boundaries moving errors toward different (more dangerous) neighbours;
  the 10.9% of deadly examples trained at under a tenth of full cost signal
  mattering more than the mean suggests; or batch size.
- **Three variables moved at once, which is my methodology error.** Mixup
  on, epochs 30 -> 10, batch 32 -> 64, and a rebuilt dataset. Run two
  therefore proves a regression and not its cause. Run three (`run3-nomix`)
  changes exactly one thing back.
- **And the two runs are not measured on the same validation split**, because
  run one's died with the pod. The comparability loss `splits.csv.gz` was
  built this morning to prevent is already biting, one run later.

### What DID work: the Lepiota data fix

| DEADLY species | Run one recall | Run two recall |
| --- | ---: | ---: |
| *Lepiota brunneoincarnata* | **47.1%** | **88.2%** |

70 Danish atlas images on top of 165 from iNaturalist -- the multi-source
`image_source` list written the same morning, untested against anything but
fixtures. Nearly doubled recall on the worst deadly species, in a run whose
other changes all went backwards. **Keep this and the rebuilt dataset.**

*L. subincarnata* reached its 400 from iNaturalist alone, so the second
source was never queried for it: the ordering rule working as designed, and
confirmed live rather than only in a test.

**My prediction about *Cortinarius orellanus* was wrong.** I flagged it as
the thinnest deadly species (37 observations, 65 images) and predicted weak
recall. It came back at **100%**. Thin is not the same as hard.

### The first silent count ever measured

```
dangerous confus.  14
  of which SILENT   1    <- the ones a user would see unwarned
```

One case in 9,403 test samples where the deadly species held under 2% of
the mass, so the app names a harmless species with no warning and no hazard
line. `make_model_card.py` refused the run on it, separately from the total,
exactly as the two dials were built to.

This number has never existed before. Run one's is **not recoverable** -- it
needed `predictions.npz`, which run one did not write.

### The confusion graph, on fresh data

`scripts/confusion_graph.py`: 13 dangerous confusions, 8 above the bar, and
**8 of 13 are NOT field lookalikes** -- the same structural finding as run
one, on a different model and a different dataset. *Galerina marginata* ->
*Sarcoscypha austriaca* (scarlet elf cup), *Amanita virosa* -> *Mucidula
mucida*, *Clitocybe rivulosa* -> *Crepidotus cesatii*. No human makes those
mistakes, so `lookalikes` could never have caught them and the
`dangerous_group` refusal was blind on all eight.

## Run three, 2026-10-28: mixup was 40% of it, and 60% is still unexplained

Curve in `docs/runs/2026-10-28-nomix.csv`. Identical to run two except
`mixup_alpha` and `cutmix_alpha` back to 0.0 -- one variable, which is what
run two should have been. Same dataset, same split, same batch size, same
10 epochs, 552 s each.

Mean validation risk over epochs 2-9, where the early noise has settled:

| | risk, epochs 2-9 | best | final top-1 |
| --- | ---: | ---: | ---: |
| Run one (30ep, batch 32, no mix) | **1.845** | 1.665 | 0.8838 |
| Run three (10ep, batch 64, no mix) | **2.571** | 1.911 | 0.8926 |
| Run two (10ep, batch 64, mixup) | **3.047** | 2.372 | 0.8900 |

**Mixup cost +0.477, which is 40% of the gap. The remaining +0.726 -- 60%,
the larger half -- is still unexplained**, and the two variables I bundled
with it are untested: `batch_size` 32 -> 64, and the rebuilt dataset.
Turning mixup off recovered less than half the regression.

**Accuracy is the same in all three runs** from epoch 2 onward, and run
three ends *highest* at 0.8926. Across every run this week, accuracy has
been almost invariant to everything tried while risk has moved by 65%.
That is the project's whole thesis arriving as an experimental result
rather than an argument: **top-1 is nearly useless as a tuning signal
here.**

**Risk no longer falls with training, and that is new.** Run one's fell to
epoch 5 (1.665) before wobbling. Runs two and three both have their minimum
at **epoch 1** and rise afterwards, so rule 6 selects a barely-trained
checkpoint in each. Something about the current setup inverts the curve's
early shape; batch size is the obvious suspect, since 64 halves the
optimiser steps per epoch (1,169 against 2,338) and moves what "epoch 1"
means.

**Run four, if it happens, is batch 32 and nothing else changed.** If risk
returns to ~1.85 it was batch size; if it stays near 2.5 it is the dataset,
and that is a harder problem because the dataset is also what fixed the
*Lepiota*.

**And run one cannot be rebuilt.** Its images and split died with its pod,
so "just ship run one's model" means shipping a checkpoint nobody can
retrain, re-split or re-measure. That is an argument for landing a good run
on the current dataset even at a slightly worse risk figure, and it is the
cost of the thing `splits.csv.gz` now prevents.

### Correction: validation risk badly overstated the gap

I judged run three off **validation** risk and reported it as 39% worse than
run one (mean 2.571 against 1.845). On the **test** split, which is what
gates release, it is **2.0% worse with FEWER dangerous confusions**.

| | top-1 | test risk | confusions | silent | *L. brunneoincarnata* | group recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Run one | 88.1% | **1.3876** | 10 | -- | 47.1% | 95.3% |
| Run two (mixup) | 80.1% | 2.0745 | 14 | 1 | 88.2% | 92.6% |
| **Run three** | 81.5% | **1.4151** | **9** | 2 | **88.2%** | 94.4% |

**The one valid comparison is runs two against three**, which share a test
split: **mixup cost 0.6594 of test risk, 47%**. One variable, same data.
Run one's split died with its pod, so every comparison against it is
indicative only -- and the validation-risk gap I quoted was, on the evidence
that counts, almost entirely an artefact of comparing across splits.

**Read the test card, not the validation curve.** The validation number is
for selecting a checkpoint within a run; it is not a figure to compare
between runs, and I used it as one for most of an afternoon.

**Where run three is genuinely behind: coverage.** Calibration fitted
T=0.7179 with a 0.74 threshold and **69.5% coverage**, against run one's
0.8177 / 0.69 / **84.5%**. The app would decline to name a species on about
one photograph in three rather than one in six, and raw ECE is 0.1172
against 0.0502. Both follow from the checkpoint being epoch 1: an
undertrained model is less confident, so fewer predictions clear the bar.
Coverage is the most user-visible number in the whole card and it is not
on the terminal summary -- read it off `calibration.json`.

**Two silent confusions**, against run two's one, on the same split.
SAFETY.md wants zero and `make_model_card.py` refused both runs for it.

## Run four, 2026-10-28: THE MODEL. batch 32, no mixup, rebuilt dataset

Curve in `docs/runs/2026-10-28-b32.csv` (epochs 2-9; 0 and 1 scrolled off the
only record of them, which is itself an argument for `nohup` and a log file).
Identical to run three except `batch_size` 64 -> 32. 588 s an epoch.

**Best on every axis that matters, against the model that has stood since
2026-10-27:**

| | Run one | Run three | **Run four** |
| --- | ---: | ---: | ---: |
| Risk-weighted error | 1.3876 | 1.4151 | **1.0820** |
| Dangerous confusions | 10 | 9 | **7** |
| Silent confusions | unknown | 2 | **2** |
| Coverage | 84.5% | 69.5% | **85.0%** |
| *L. brunneoincarnata* | 47.1% | 88.2% | **88.2%** |
| Deadly group recall | 95.3% | 94.4% | **95.7%** |
| Top-1 | 88.1% | 81.5% | 87.1% |
| Genus | 91.9% | 86.3% | 91.1% |

**22% safer than run one, for one point of top-1** -- which is the trade
rule 6 exists to make, now paid in the direction the rule predicted.

**Batch size was crushing coverage, through checkpoint selection.** At 64
the risk minimum landed on epoch 1, so rule 6 shipped a barely-trained model
(top-1 0.8171) that was too unconfident to clear its own threshold: coverage
69.5%, raw ECE 0.1172. At 32 the minimum moved to **epoch 3** (top-1 0.8768)
and coverage went to 85.0% with raw ECE 0.0627. The lesson is not "32 is
better" -- it is that **a hyperparameter can wreck the product through the
selection rule without touching model quality at all**, and coverage is
where you see it. Nothing in the terminal summary shows coverage; it is in
`calibration.json`.

**Decomposition of run two's regression, using only same-split, one-variable
comparisons (mean validation risk, epochs 2-9):**

```
run2  3.047   mixup on,  batch 64
run3  2.571   mixup off, batch 64     mixup          +0.477
run4  2.361   mixup off, batch 32     batch 64 vs 32 +0.210
```

Mixup was the larger half and is **not** coming back without a specific
reason: it cost 0.66 of *test* risk on the one clean comparison available.

**Run one remains +0.516 away on validation and is BEHIND on test**, which
is the third reminder today that cross-split validation comparisons mislead.
Run one's split died with its pod; its validation figure is not comparable
to anything and never will be.

### What is still wrong: 2 silent confusions

SAFETY.md wants zero and `make_model_card.py` refused the run. Two cases in
9,403 where a deadly species held under 2% of the mass, so the app names a
harmless species with no warning and no hazard line.

**I expected `data/model-confusions.json` to cover them. Measured
2026-10-29: it covers NEITHER.** The reasoning was that the empirical pair
rule fires on *rank* rather than mass, so a silent confusion whose deadly
species is anywhere in the top five becomes a `dangerous_group` refusal.
The qualifier was doing all the work and I did not check it. Run four's
two silent confusions put the deadly species at **rank 40** and **rank
21**, and `straddles_dangerous_pair` reads `ranked[:5]`. Simulated through
the real `SafetyLayer` with the fitted 0.65 threshold, adding the graph
changes neither verdict by a single character.

**What the app actually shows is better than the earlier note said, and
the note was wrong in the reassuring direction.** It claimed these two
cases "name a harmless species with no warning and no hazard line". They
do not:

| true species | deadly rank | mass | verdict | headline |
| --- | ---: | ---: | --- | --- |
| *Inocybe erubescens* (deadly fibrecap) | 40 | 1.07% | `GROUP` | "This looks like a *Gymnopilus* species" |
| *Lepiota subincarnata* (fatal dapperling) | 21 | 1.11% | `UNCERTAIN` | "I'm not sure what this is" |

So one is a full refusal -- the app doing exactly its job -- and the other
names a *genus*, not a species, at 57%. Neither is the confident harmless
name the note described. The fatal dapperling case needs no exception at
all. The fibrecap one does: a user told "a *Gymnopilus* species" has been
given something to act on, and it is wrong.

**The remedy is the mass threshold, not the graph, and it is cheap.** Both
sat just under the 2% line. Sweeping it on run four's test split:

| threshold | photographs warned | false alarms | deadly left unwarned |
| ---: | ---: | ---: | ---: |
| 2.00% (current) | 8.5% | 1 in 20 | **4** |
| 1.50% | 9.3% | 1 in 17 | 3 |
| **1.00%** | 10.5% | 1 in 14 | **0** |
| 0.50% | 13.0% | 1 in 10 | 0 |

One percent takes the unwarned deadly count to zero for one extra false
alarm in roughly every seventy photographs. Against this project's own
stated asymmetry -- a false alarm costs a wasted foraging trip, a miss
costs a liver -- that is not a close call.

**Done on 2026-10-29, under a rule rather than an optimum.** The threshold
is now **1%**, and what justifies it is stated in advance: **the highest
threshold at which no genuinely deadly mushroom is shown with no hazard at
all.** That is decidable before looking at any number, and it is robust --
every setting from 1% down to 0.1% achieves zero, so the rule picks the
least intrusive of them rather than a point fitted to a curve.

**The project's own risk matrix would argue for lower, and it is wrong
here.** `risk_weight` prices a missed deadly species at 1000 and a false
deadly alarm at 2, so the decision-theoretic trigger is 2/1002 = **0.2%**.
That derivation assumes misses keep falling as the threshold drops. They
do not: they reach zero at 1%, and below that the app only buys false
alarms. Measured on run four, counting a failure as *truly deadly, top
candidate harmless, mass rule quiet* -- what a user actually sees, rather
than every deadly photograph the mass rule happened not to fire on:

| threshold | warned | silent | extra alarms | cost at 1000:2 |
| ---: | ---: | ---: | ---: | ---: |
| 2.00% | 8.5% | **2** | 243 | 2,486 |
| **1.00%** | 10.5% | **0** | 349 | **698** |
| 0.50% | 13.0% | 0 | 492 | 984 |
| 0.20% | 18.1% | 0 | 782 | 1,564 |
| 0.10% | 23.3% | 0 | 1,100 | 2,200 |

With no mass rule at all: 7 silent, cost 7,000.

**The circularity is reduced, not eliminated, and the difference matters.**
Where the rule lands still depends on data, and the data available was the
test split that gates release. What the split supports *without*
circularity is the weaker and sufficient claim that **2% was too high** --
it leaves silent cases where everything below it to 0.1% does not.
Confirming the exact figure needs validation predictions. `--split val
--probs-out predictions-val.npz` is now in the run-book, in
`finish_run.py`'s artefact list and has a gitignore negation; run five
confirms it natively.

**Both of run four's silent confusions sat at 1.07% and 1.11%** -- just the
wrong side of the old line. Simulated through the real `SafetyLayer` at the
fitted 0.65, both now carry the full lethal warning and `deadly_in_play` is
true, which also keeps the follow-up questions expanded on those screens.
Run four therefore passes SAFETY.md's zero-silent requirement, and
`data/model-confusions.json` drops from five pairs to three: two of them
existed only as cover for confusions the mass rule could not see.

**`scripts/rescore_run.py` brought the card into step with no GPU.** Every
threshold-dependent figure in a finished run is recomputed from
`predictions.npz`; accuracy, risk, deadly recall and the coverage curve are
left alone because they do not depend on where the warning fires. The
record is appended rather than overwritten -- `rescored` carries the date,
the old and new thresholds and the file -- for the same reason an incident
outcome is appended: a recomputed figure must never read as a measured one.
This is the second question `predictions.npz` has answered that could not
otherwise have been asked at all.
- **The confusion graph's threshold was filtering out exactly the silent
  confusions, which is the one thing it exists to catch.** Found on run
  four's real output: all three pairs it kept were single occurrences with
  high deadly mass, and **both silent confusions were dropped**. The rule
  was `count >= 2 OR max_deadly_mass >= 0.10` -- so it kept what
  `safety.py`'s 2% mass rule already warns about and discarded what the mass
  rule cannot see. The graph is the only cover a silent confusion has,
  because its pair rule fires on **rank** rather than mass.
  `silent` now short-circuits both thresholds: a confusion the mass rule
  would miss is kept however rare, and each pair records how many of its
  occurrences were silent. That is rule 3 applied to this file -- a
  one-in-nine-thousand chance of a user being shown a harmless name for a
  deadly mushroom, with no warning and no hazard line, is not noise to
  threshold away. The false refusal costs a wasted foraging trip; the miss
  is the reason the project exists. The guard against one error becoming a
  permanent refusal still applies to everything that is not silent.
  **Regenerating the graph needs no GPU and no pod** -- `predictions.npz` is
  committed, which is what committing it was for.

## Run five, 2026-10-30: zero silent confusions, and a label space that broke every comparison

Curve in `ml/runs/run5/train.log`, which exists because the run was started
under `nohup` -- the first run whose epochs 0 and 1 survive. 271 species,
104,413 images (83,461 train / 10,490 val / 10,462 test), ViT-B/16 at
384 px, 10 epochs, 662 s each on an **A40 at $0.60/hr**. About £2.30.

**The headline is `silent_dangerous_confusion_count: 0`, on test AND on
validation.** It has never been zero before. Run one's was never
measurable, run two's was 1, runs three and four were 2 each, and run
four's only reached zero by `rescore_run.py` after the mass threshold
moved. This one is zero natively, at the 1% threshold, on 10,462 test
samples and again on 10,490 validation samples.

**That second number is the one that matters beyond this run.** The 1%
threshold was chosen on run four's *test* split -- the split that gates
release -- and the note recording it said so: "the circularity is reduced,
not eliminated", with `--split val --probs-out predictions-val.npz` put in
the run-book to confirm it natively. **`predictions-val.npz` is committed
and it confirms it.** The threshold is no longer fitted to its own gate.

### Do not compare run five to run four. The label space changed.

| | Run four | Run five |
| --- | ---: | ---: |
| classes | 244 | **271** |
| top-1 | 87.1% | 83.3% |
| test risk | 1.0820 | 2.0766 |
| dangerous confusions | 7 | 18 |
| **silent** | 2 (0 rescored) | **0** |
| coverage | 85.0% | 72.6% |
| deadly group recall | 95.7% | 93.3% |

Every row of that table is across **different label spaces, different
datasets and different splits**, which makes it the fourth time this week
the project has been tempted by a comparison it cannot make. The first
three were across splits; this one is worse, because 27 extra classes make
top-1 a harder question and risk a bigger sum. The table is a record, not
a result. **The only sound evidence from run five is internal to run
five**, and that is the curve.

### What the curve says: rule 6 picked out of a noise band

```
epoch 0 | top1 0.6504 | risk 2.244
epoch 1 | top1 0.8296 | risk 1.683   <- selected, and shipped
epoch 2 | top1 0.8583 | risk 1.961
epoch 3 | top1 0.8688 | risk 1.816
epoch 4 | top1 0.8726 | risk 1.802
epoch 5 | top1 0.8754 | risk 2.208
epoch 9 | top1 0.8838 | risk 2.010
```

Risk across epochs 1-4 is 1.683 / 1.961 / 1.816 / 1.802 -- a **spread of
0.278 with no trend**, the same noise band run one showed at 1.665 / 1.975
/ 1.809 / 1.684 and which that run's note explicitly warned against
trusting the argmin of. Over the same four epochs top-1 climbs **4.3
points**. So epoch 4 is 4.3 points more accurate for 0.119 more risk, which
is inside the noise.

**Coverage is what paid for it: 72.6%, against run four's 85.0%.** Same
mechanism as run three -- an under-trained checkpoint is less confident, so
fewer predictions clear the fitted threshold and the app declines to name a
species on more than one photograph in four. Temperature came out 0.7603
with a 0.74 threshold. Calibration itself is excellent (val ECE 0.0892 ->
**0.0102**, test 0.0184), so this is not a calibration failure; it is a
well-calibrated under-trained model honestly reporting that it is unsure.

**Epoch 4's weights do not exist.** `output.save_top_k` was removed
deliberately -- "a top-k selected on the wrong metric is a footgun" -- so
there is one `best.pt` and it is epoch 1. Nothing on the pod could have
produced epoch 4, and the pod is stopped.

**This is rule 6 working as written and costing more than it saved**, which
is a different thing from rule 6 being wrong. The rule exists because run
one would otherwise have shipped a checkpoint 71% more dangerous for 0.40
of a point less accuracy, and it earned its keep there. What run five adds
is that **the rule has no notion of a tie**: it takes the argmin of a noisy
quantity, and when the minimum sits inside a band the metric cannot resolve
it discards real accuracy and real coverage for a difference that is not
there. Any fix is a change to the project's central safety mechanism and
wants deciding deliberately, not patched. The honest framings are a
tolerance ("lowest risk, then most accurate among epochs within X of it")
or keeping the few checkpoints the band contains so the choice is
reviewable afterwards -- which is `save_top_k` again, and the objection to
it was selection on the wrong metric, not retention.

**`Lepiota brunneoincarnata` fell to 73.9%**, from 88.2% in runs two
through four, with the same multi-source `image_source` fix in place. The
likely cause is the epoch-1 checkpoint rather than the data, and that is a
prediction to check rather than a conclusion -- the thinnest deadly species
is where an under-trained model should show first. Three deadly species
still came back at 100% (*A. phalloides*, *C. orellanus*, *G. esculenta*),
and *C. orellanus* has now done so twice, which retires the "thin means
weak recall" prediction for good.

### Operational findings from the night

- **`nohup ... > train.log` is not optional, and the log goes in git.** 2.5
  KB for ten epochs, and it holds epochs 0 and 1, which scroll off the only
  terminal that ever shows them -- run four's are gone. The shape of the
  first epochs is exactly what rule 6 turns on, so losing them loses the
  ability to tell a trend from a noise band after the fact.
- **A fourth gitignore rule swallowed a paid run's artefact.** Not
  `ml/runs/**` this time: the bare `*.log` in the Node/Expo section, which
  sits **after** the run negations, and the last matching pattern wins. The
  negation therefore has to go after `*.log`, not with its siblings.
  Caught only because `git status` named it -- `git add` exits 0 having
  added nothing, which is how the previous three got through.
- **A test can pass on the strength of a file not existing.**
  `test_the_irrecoverable_ones_are_marked_as_such` searched the whole of
  `finish_run.py`'s output for the last line mentioning `splits.csv.gz`.
  That worked only while the file was absent from the checkout; run five
  committed it, so it reports `ok`, never reaches the REFUSING block, and
  the search walked past the table and asserted against `git commit -m
  "Run: ..."`. The test started failing the moment the project did the
  thing the file exists to make possible.
- **`runpodctl send` does not upload. It waits.** It prints a code and then
  holds the file open until a receiver connects -- no progress bar, no
  activity, nothing to see. Run five's first `manifest.parquet` send was
  Ctrl+C'd for looking stalled.
- **`runpodctl` is not on Windows**, and there is no winget or choco
  package. On Windows the **Jupyter file browser is the faster route, not
  the fallback**: `https://<pod-id>-8888.proxy.runpod.net/lab`, where the
  pod id is the first part of the web terminal's own hostname. 330 MB came
  down in a couple of minutes. The run-book had it the other way round.
- **`manifest.parquet` is ~7 MB, not the ~20 the run-book claimed.**
- **A token pasted at a hidden prompt that does not take it lands on
  screen**, in shell history, and in any screenshot. Martin's fine-grained
  PAT did exactly that and was revoked within minutes. Prefer
  `git remote set-url origin https://<user>:<token>@github.com/...` on a
  pod that is about to be destroyed, and never on a machine that is not.
