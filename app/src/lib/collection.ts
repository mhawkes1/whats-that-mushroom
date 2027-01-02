/**
 * The card ladder: what a user has earned on each species, from their own log.
 *
 * NOT WIRED IN. Nothing imports this yet, by design -- the logic exists so it
 * can be argued with before any screen depends on it. See the sketch for why
 * the rungs are what they are.
 *
 * The one rule that is a safety rule rather than a design choice:
 * **a `dangerous_group` observation awards no species card at all.** Under
 * that verdict the app named neither half of the pair, and `summarise()` in
 * observationLog.ts already refuses to put a species name on the history row.
 * A collection that quietly awarded a Death Cap card for the same observation
 * would have the two surfaces disagreeing about what the app said, and the
 * card wall is the one people screenshot.
 *
 * Two things this needed that the log did not record, which is what writing
 * the module before the screen was for. **Both landed on 2027-01-02**,
 * Martin's call, and the Fungarium stayed parked -- they are fields on the
 * log, not a feature:
 *
 *   1. `initialVerdict`. "Resolved" means the user's evidence moved the app
 *      off a refusal, and the log keeps only the latest verdict because the
 *      result screen saves again after every answer. Without it an entry
 *      cannot prove a lift, so it caps at `evidenced` -- under-claiming,
 *      which is the right direction for this project.
 *   2. `dangerousPair`. The pair behind a `dangerous_group` verdict was in
 *      the prose of `detail` and nowhere else. The client has no lookalike
 *      graph, so it could not recover which two species straddled; the API
 *      now returns the keys, under that verdict alone.
 *
 * **What does not change is every entry recorded before that date.** Both
 * fields are optional because `ENTRY_VERSION` was deliberately not bumped
 * -- a bump discards the user's whole history, and for an additive field
 * that is a worse trade than an old entry reading as it always did. So on a
 * log predating 2027-01-02 a card still caps at `evidenced` and a pair card
 * still never accrues, exactly as described above. `liftedARefusal` treats a
 * missing `initialVerdict` as unknowable, and unknowable is not yes.
 *
 * **Where it goes, decided before anyone builds it: inside the Me tab,
 * beside the history. Not the home screen, and not a fourth tab.** The two
 * are the same data sorted differently -- the log is what happened, in order;
 * this is what you established, by species -- which is the arrangement Birdex
 * itself uses, where the collection is a tab and never the front page.
 *
 * The home screen keeps its observation count, and the reason is the reason
 * the named/unnamed tiles came down on 2026-11-21. That count is what the
 * user DID: a count of times they pressed a button, beyond dispute, needing
 * nobody. "6 of 271 found" is a completion score against a species list, and
 * on a list where ten entries can kill you a progress bar is the wrong shape.
 * It is also the only place the app says "on 147 of these I would not name a
 * species", which a card wall structurally cannot say -- it can only show
 * what WAS collected, never what the app declined to do.
 *
 * So nothing here may put a number on the home screen. "12 observations ·
 * 6 species established" looks like a small addition and is the species
 * count walking back in through the side door.
 *
 * **The History screen is already the evidence-gathering surface, and that
 * is the real argument for building this at all.** Open an entry there today
 * and it offers "Take a spore print" -- which works on a record weeks old,
 * because the timer carries the LOG id rather than a server session -- and
 * "Reopen", which re-identifies from the stored photographs and replays every
 * answer. Those two buttons are precisely the actions that move a card from
 * `evidenced` to `resolved`.
 *
 * So the Fungarium adds no behaviour. Every action it would reward exists,
 * is tested, and is shipping; what is missing is only somewhere for the
 * result to show, sorted by species rather than by date. That is a far
 * better reason to build it than retention was, and it is also why the cost
 * estimate is art and attention rather than engineering.
 *
 * It is worth reading `HistoryScreen.tsx` before designing any of the screens
 * here, for one more reason: `caveats()` recomputes against `/health` on every
 * render rather than trusting what was stored, so a row six months old still
 * says the model has changed or was never calibrated. A card wall that states
 * anything about an identification owes the reader the same treatment.
 */
import type { Verdict } from './api';

export type Tier = 'unseen' | 'seen' | 'evidenced' | 'resolved' | 'found-again';

/** Ascending. A card never moves down this list. */
export const TIERS: readonly Tier[] = [
  'unseen', 'seen', 'evidenced', 'resolved', 'found-again',
] as const;

/** Verdicts that mean the app would not commit to a species. */
const REFUSALS: readonly Verdict[] = ['group', 'uncertain', 'dangerous_group'];

/** Two finds count as different places beyond this, in metres. The same wood
 *  on two Sundays is one place; the point of the rung is recognising a species
 *  somewhere else. */
export const DIFFERENT_PLACE_M = 500;

/** What this module needs from a log entry. `Observation` now satisfies all
 *  of it, including the two optional fields -- which stay optional here for
 *  the same reason they are optional there: an entry recorded before they
 *  existed is kept rather than discarded, and arrives without them. */
export interface Logged {
  observationId: string;
  recordedAt: number;
  photos: { top?: string; side?: string; underside?: string; base?: string };
  place: { latitude: number; longitude: number } | null;
  answers: Record<string, string>;
  verdict: Verdict;
  candidates: { speciesKey: string }[];
  /** The verdict when the result first arrived, before any answers. */
  initialVerdict?: Verdict;
  /** The two species a `dangerous_group` verdict straddled. */
  dangerousPair?: [string, string];
}

export interface Evidence {
  views: number;
  answers: number;
  sporePrint: boolean;
}

export interface SpeciesCard {
  speciesKey: string;
  tier: Tier;
  /** Every observation that contributed, oldest first. */
  observations: number;
  firstAt: number;
  /** The best evidence given on any single observation of this species. */
  best: Evidence;
  /** Observations where the user's evidence lifted a refusal. */
  resolvedAt: number[];
}

export interface PairCard {
  key: string;
  species: [string, string];
  metAt: number[];
}

export interface Collection {
  species: Record<string, SpeciesCard>;
  pairs: Record<string, PairCard>;
}

const SPORE_PRINT = 'spore_print_colour';

export function evidenceOf(entry: Logged): Evidence {
  const views = [entry.photos.top, entry.photos.side, entry.photos.underside,
                 entry.photos.base].filter(Boolean).length;
  const keys = Object.keys(entry.answers ?? {});
  return {
    views,
    answers: keys.length,
    sporePrint: keys.includes(SPORE_PRINT) && !!entry.answers[SPORE_PRINT],
  };
}

/** More than a single snapshot: another angle, a couple of answers, or the
 *  twelve-hour job. Any one of the three is enough. */
export function isEvidenced(e: Evidence): boolean {
  return e.views >= 2 || e.answers >= 2 || e.sporePrint;
}

/** Did this entry's evidence move the app off a refusal? Unknowable for an
 *  entry saved before `initialVerdict` existed, and unknowable is not yes. */
export function liftedARefusal(entry: Logged): boolean {
  return entry.verdict === 'species'
    && entry.initialVerdict !== undefined
    && REFUSALS.includes(entry.initialVerdict);
}

/** Great-circle metres. Good to well under the threshold at these distances. */
export function metresBetween(
  a: { latitude: number; longitude: number },
  b: { latitude: number; longitude: number },
): number {
  const R = 6371000, rad = Math.PI / 180;
  const dLat = (b.latitude - a.latitude) * rad;
  const dLon = (b.longitude - a.longitude) * rad;
  const s = Math.sin(dLat / 2) ** 2
    + Math.cos(a.latitude * rad) * Math.cos(b.latitude * rad) * Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.asin(Math.min(1, Math.sqrt(s)));
}

const dayOf = (ms: number) => new Date(ms).toISOString().slice(0, 10);

/** Two resolves, on different days, far enough apart to be somewhere else.
 *  A missing location cannot prove "somewhere else", so it does not. */
function foundAgain(entries: Logged[]): boolean {
  const lifts = entries.filter(liftedARefusal);
  for (let i = 0; i < lifts.length; i++) {
    for (let j = i + 1; j < lifts.length; j++) {
      const a = lifts[i], b = lifts[j];
      if (dayOf(a.recordedAt) === dayOf(b.recordedAt)) continue;
      if (!a.place || !b.place) continue;
      if (metresBetween(a.place, b.place) >= DIFFERENT_PLACE_M) return true;
    }
  }
  return false;
}

/**
 * Build the collection from a log.
 *
 * Only the LEADING candidate of an entry counts. Everything the app ranked
 * below it was a possibility it did not settle on, and a card wall filled
 * from the whole candidate list would claim far more than the app ever said.
 */
export function collect(log: readonly Logged[]): Collection {
  const bySpecies = new Map<string, Logged[]>();
  const pairs: Record<string, PairCard> = {};

  for (const entry of log) {
    if (entry.verdict === 'out_of_scope') continue;

    if (entry.verdict === 'dangerous_group') {
      // No species card, ever. The pair, if the API told us which two.
      const pair = entry.dangerousPair;
      if (pair) {
        const species = [...pair].sort() as [string, string];
        const key = species.join('|');
        (pairs[key] ??= { key, species, metAt: [] }).metAt.push(entry.recordedAt);
      }
      continue;
    }

    const top = entry.candidates[0]?.speciesKey;
    if (!top) continue;
    const bucket = bySpecies.get(top) ?? [];
    bucket.push(entry);
    bySpecies.set(top, bucket);
  }

  const species: Record<string, SpeciesCard> = {};
  for (const [speciesKey, entries] of bySpecies) {
    entries.sort((a, b) => a.recordedAt - b.recordedAt);
    const evidences = entries.map(evidenceOf);
    const best = evidences.reduce((acc, e) => ({
      views: Math.max(acc.views, e.views),
      answers: Math.max(acc.answers, e.answers),
      sporePrint: acc.sporePrint || e.sporePrint,
    }), { views: 0, answers: 0, sporePrint: false });

    const resolvedAt = entries.filter(liftedARefusal).map((e) => e.recordedAt);

    let tier: Tier = 'seen';
    if (isEvidenced(best)) tier = 'evidenced';
    if (resolvedAt.length > 0) tier = 'resolved';
    if (foundAgain(entries)) tier = 'found-again';

    species[speciesKey] = {
      speciesKey,
      tier,
      observations: entries.length,
      firstAt: entries[0].recordedAt,
      best,
      resolvedAt,
    };
  }

  return { species, pairs };
}

/** For a species with no card yet. */
export function tierOf(collection: Collection, speciesKey: string): Tier {
  return collection.species[speciesKey]?.tier ?? 'unseen';
}
