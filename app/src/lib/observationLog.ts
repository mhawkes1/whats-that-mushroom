/**
 * The observation log.
 *
 * What the user photographed, where and when, and what the app was willing to
 * say about it. Local to the device; nothing here is uploaded.
 *
 * ## Why a history is a safety feature and not a trophy cabinet
 *
 * At the moment of identification the user sees the whole answer: the verdict,
 * the refusal if there was one, the warnings, the question that would settle
 * it. Three weeks later they see a thumbnail and whatever text sits beside it.
 * Everything that made the original answer honest has fallen away, and the
 * strongest thing left on the row is what they will remember.
 *
 * So the log stores the verdict, not the name. `summarise` leads with what the
 * app was willing to assert, and for every verdict except `species` it names
 * no species at all -- the same rule the API shape already enforces, where
 * there is no field carrying a bare answer and a caller has to read `verdict`
 * to know whether `candidates[0]` means anything. A list row is read at a
 * glance and out of context, which is exactly the condition under which a
 * species name becomes an answer.
 *
 * Refusals are logged like everything else. A history that quietly kept only
 * the confident identifications would misrepresent the app to its own user,
 * and the refusals are the product.
 *
 * ## Confidence does not keep
 *
 * A number recorded before calibration was fitted is not a probability, and
 * saying so once at the time is not enough -- the entry outlives the sentence.
 * Each entry carries the model version and the calibration state it was
 * recorded under, and `caveats` compares them against the app as it stands
 * now. This is rule 4 extended along the time axis.
 */

import AsyncStorage from '@react-native-async-storage/async-storage';

import type { IdentifyResponse, Toxicity, Verdict } from './api';

const STORAGE_KEY = 'observation-log';

/**
 * The shape stored on disk. Anything else is discarded on read.
 *
 * Still 1 after `initialVerdict` and `dangerousPair` were added on
 * 2027-01-02, and deliberately. `isEntry` drops every entry whose version
 * does not match, so a bump deletes the user's whole history -- and both
 * fields are ADDITIVE: an entry without them reads exactly as it did
 * before, and the one consumer that cares treats a missing
 * `initialVerdict` as "cannot prove a lift", which is the safe direction.
 * Bump this only for a change that makes an old entry render wrongly.
 */
const ENTRY_VERSION = 1;

/**
 * Old entries fall off the end.
 *
 * The photographs are referenced, not copied, so what grows is the JSON --
 * but AsyncStorage is a single blob per key and rewriting an unbounded one on
 * every identification is how a fast app becomes a slow one.
 */
export const MAX_ENTRIES = 200;

export interface LoggedCandidate {
  /**
   * The taxonomy key, not only the name.
   *
   * An incident report is graded by looking these up server-side, and a
   * scientific name is not a key. Reporting an old observation with names in
   * place of keys would make every candidate unrecognisable, so a report of a
   * warning the user disputes would be graded as a warning that never
   * happened -- the opposite classification.
   */
  speciesKey: string;
  scientificName: string;
  commonName: string | null;
  confidence: number;
  toxicity: Toxicity;
}

export interface Place {
  latitude: number;
  longitude: number;
}

export interface Observation {
  version: number;
  observationId: string;
  recordedAt: number;
  /** URIs, not copies. The OS may evict a camera cache file; see `photoUri`. */
  photos: { top?: string; side?: string; underside?: string; base?: string };
  place: Place | null;
  /** What was answered on the field-notes form before identifying. */
  fieldNotes: Record<string, string>;
  /** What was answered afterwards, question by question. */
  answers: Record<string, string>;

  verdict: Verdict;
  headline: string;
  detail: string;
  candidates: LoggedCandidate[];
  warnings: string[];
  deadlyInPlay: boolean;
  modelVersion: string;
  calibrated: boolean;

  /**
   * The verdict the result arrived at, before any question was answered.
   *
   * `verdict` is where the user GOT to -- the result screen saves again
   * after every answer and the entry is keyed on the observation id, so
   * the last write wins, which is right for a history row. That loses the
   * one thing needed to say the user's evidence changed the answer: an
   * entry reading `species` cannot distinguish a photograph the app named
   * outright from a refusal three answers lifted.
   *
   * Written once, on the first save, and carried forward by every later
   * one. A reopened observation takes it from the entry it is replacing,
   * because `reopen()` replays the stored answers before this screen ever
   * sees a result -- so the first verdict a reopened screen is handed is
   * the answered one, and recording it here would overwrite the genuine
   * starting point with the finishing one.
   */
  initialVerdict?: Verdict;

  /**
   * The two species keys a `dangerous_group` verdict straddled.
   *
   * **Not an identification, and nothing may render it as one.**
   * `summarise` names no species under this verdict and that is unchanged:
   * the pair is two things the app refused to choose between, which on a
   * glanceable row weeks later is two guesses to pick from. It is stored
   * for the same reason the candidates are stored as keys rather than
   * names -- so a later reader can look them up -- and because the client
   * carries no lookalike graph and cannot recover the pair from `detail`,
   * which states it in English.
   *
   * Absent under every other verdict, and absent from an entry recorded
   * against a server that did not send it.
   */
  dangerousPair?: [string, string];
}

// --- Building an entry -------------------------------------------------------

export function fromResult(
  result: IdentifyResponse,
  extras: {
    photos?: { top?: string; side?: string; underside?: string };
    place?: Place | null;
    fieldNotes?: Record<string, string>;
    answers?: Record<string, string>;
    now?: number;
    /**
     * Keep an existing entry's identity instead of taking the server's.
     *
     * A reopened observation is re-identified from the stored photographs,
     * which gets a FRESH `observation_id` from the server -- that id is the
     * live session, used for answering questions. The log entry is the
     * user's record of a mushroom they found on a Tuesday, and must keep
     * its own id and time or reopening it appears in the history as a
     * second find, today, of the same mushroom.
     */
    identity?: { observationId: string; recordedAt: number };
    /**
     * The verdict an EXISTING entry for this observation started at.
     *
     * Given whenever this save continues an entry rather than creating
     * one, which is every save but the first. Omitted, the result's own
     * verdict is taken as the starting point -- correct exactly once, on
     * arrival, before any question has been answered.
     */
    initialVerdict?: Verdict;
  } = {},
): Observation {
  const pair =
    result.verdict === 'dangerous_group' && result.dangerous_pair?.length === 2
      ? ([result.dangerous_pair[0], result.dangerous_pair[1]] as [string, string])
      : undefined;

  return {
    version: ENTRY_VERSION,
    observationId: extras.identity?.observationId ?? result.observation_id,
    recordedAt: extras.identity?.recordedAt ?? extras.now ?? Date.now(),
    photos: { ...(extras.photos ?? {}) },
    place: extras.place ?? null,
    fieldNotes: { ...(extras.fieldNotes ?? {}) },
    answers: { ...(extras.answers ?? {}) },

    verdict: result.verdict,
    headline: result.headline,
    detail: result.detail,
    candidates: result.candidates.map((candidate) => ({
      speciesKey: candidate.species_key,
      scientificName: candidate.scientific_name,
      commonName: candidate.common_names[0] ?? null,
      confidence: candidate.confidence,
      toxicity: candidate.toxicity,
    })),
    // Stored with the entry rather than recomputed. A warning is part of what
    // the user was told, and what they were told does not change later.
    warnings: [...result.warnings],
    deadlyInPlay: result.deadly_in_play,
    modelVersion: result.model_version,
    calibrated: result.calibrated,

    initialVerdict: extras.initialVerdict ?? result.verdict,
    // Only under the verdict it belongs to. The server sends it nowhere
    // else, and a pair stored beside a `species` verdict would be a pair
    // the app had in fact chosen between -- recorded as one it would not.
    ...(pair ? { dangerousPair: pair } : {}),
  };
}

// --- Reading an entry back ---------------------------------------------------

export type Tone = 'danger' | 'caution' | 'confident';

export interface Summary {
  line: string;
  tone: Tone;
}

/**
 * The one line a history row shows.
 *
 * Only a `species` verdict names a species. Everything else describes what the
 * app declined to do, because a name on a glanceable row is read as the
 * answer whatever sits around it -- including a `dangerous_group`, where the
 * result screen does name both halves of the pair. Naming both is a warning
 * when the refusal is on the screen beside it; in a scrolling list, six weeks
 * on, it is two guesses to choose between.
 */
export function summarise(entry: Observation): Summary {
  const tone: Tone = entry.deadlyInPlay
    ? 'danger'
    : entry.verdict === 'species'
      ? 'confident'
      : 'caution';

  switch (entry.verdict) {
    case 'species': {
      const top = entry.candidates[0];
      return {
        line: top ? `Most likely ${top.scientificName}` : entry.headline,
        tone,
      };
    }
    case 'group':
      return { line: 'Narrowed to a group, not to a species', tone };
    case 'dangerous_group':
      return { line: 'Refused — a species that can kill was in play', tone };
    case 'out_of_scope':
      return { line: 'Not recognised as anything I know', tone };
    case 'uncertain':
    default: {
      const n = entry.candidates.length;
      return {
        line: n ? `Not identified — ${n} possibilit${n === 1 ? 'y' : 'ies'}` : 'Not identified',
        tone,
      };
    }
  }
}

/**
 * What this entry can no longer be read as, given the app as it stands now.
 *
 * Returned as a list rather than a single worst case: "recorded before
 * calibration" and "a different model produced this" are separate facts and
 * neither substitutes for the other.
 *
 * `current` is null when the app could not reach the service. The calibration
 * caveat still applies -- it is a fact about the entry and needs nothing to
 * compare against -- while the drift caveat cannot be asserted or ruled out,
 * so it is left unsaid rather than guessed either way.
 */
export function caveats(
  entry: Observation,
  current: { modelVersion: string; calibrated: boolean } | null,
): string[] {
  const out: string[] = [];
  if (!entry.calibrated) {
    out.push(
      'The confidences here were never calibrated. Read them as an ordering, not as probabilities.',
    );
  }
  if (current && entry.modelVersion !== current.modelVersion) {
    out.push(
      `Recorded by model ${entry.modelVersion}; this app now runs ${current.modelVersion}. ` +
        'The same photograph may not give the same answer.',
    );
  }
  return out;
}

export function recencyLabel(recordedAt: number, now: number = Date.now()): string {
  const days = Math.floor((now - recordedAt) / (24 * 60 * 60 * 1000));
  if (days < 0) return 'Just now';
  if (days === 0) return 'Today';
  if (days === 1) return 'Yesterday';
  if (days < 30) return `${days} days ago`;
  const months = Math.floor(days / 30);
  if (months < 12) return `${months} month${months === 1 ? '' : 's'} ago`;
  const years = Math.floor(days / 365);
  return `${years} year${years === 1 ? '' : 's'} ago`;
}

/** The first photograph there is, or null. Slots may be empty or evicted. */
export function photoUri(entry: Observation): string | null {
  return entry.photos.top ?? entry.photos.side ?? entry.photos.underside ?? null;
}

// --- The list ----------------------------------------------------------------

/**
 * Fold one entry into the log. Pure, so the ordering and capping rules can be
 * reasoned about without touching storage.
 *
 * Keyed on `observation_id`, and the newer copy wins. Answering a question
 * changes the verdict -- often from a refusal to an identification, or the
 * reverse -- and the log holds where the user got to, not where they started.
 */
export function merge(existing: Observation[], entry: Observation): Observation[] {
  const kept = existing.filter((e) => e.observationId !== entry.observationId);
  return [entry, ...kept]
    .sort((a, b) => b.recordedAt - a.recordedAt)
    .slice(0, MAX_ENTRIES);
}

function isEntry(value: unknown): value is Observation {
  const e = value as Partial<Observation> | null;
  return (
    !!e &&
    typeof e === 'object' &&
    e.version === ENTRY_VERSION &&
    typeof e.observationId === 'string' &&
    e.observationId.length > 0 &&
    typeof e.recordedAt === 'number' &&
    Number.isFinite(e.recordedAt) &&
    typeof e.verdict === 'string' &&
    Array.isArray(e.candidates) &&
    Array.isArray(e.warnings)
  );
}

/**
 * Entries that do not parse are dropped, not repaired.
 *
 * A half-understood record would render as a mushroom the user photographed
 * with some of the qualification missing, which is worse than a record that
 * is not there.
 */
export function parseLog(raw: string | null): Observation[] {
  if (!raw) return [];
  try {
    const parsed = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    return parsed.filter(isEntry).sort((a, b) => b.recordedAt - a.recordedAt);
  } catch {
    return [];
  }
}

// --- Storage -----------------------------------------------------------------
//
// Every accessor swallows its own failure, as the spore print timer's do. A
// log that cannot be written is a lost record; a log that throws on the way
// back from an identification loses the identification too.

export async function readLog(): Promise<Observation[]> {
  try {
    return parseLog(await AsyncStorage.getItem(STORAGE_KEY));
  } catch {
    return [];
  }
}

async function write(entries: Observation[]): Promise<boolean> {
  try {
    await AsyncStorage.setItem(STORAGE_KEY, JSON.stringify(entries));
    return true;
  } catch {
    return false;
  }
}

/**
 * Every write is read-modify-write over a single blob, so they are queued.
 *
 * The result screen saves on arrival and again after each answer, and an
 * answer arriving while the previous save is still in flight would have the
 * second read miss the first write. The entries involved carry the same
 * observation id, so the loss would usually be invisible -- which is exactly
 * why it is worth ruling out rather than reasoning about.
 */
let queue: Promise<unknown> = Promise.resolve();

function serialised<T>(work: () => Promise<T>): Promise<T> {
  const next = queue.then(work, work);
  // A rejection must not poison the queue for everything behind it.
  queue = next.catch(() => undefined);
  return next;
}

/** Save an entry, replacing any earlier copy of the same observation. */
export async function record(entry: Observation): Promise<boolean> {
  return serialised(async () => write(merge(await readLog(), entry)));
}

export async function forget(observationId: string): Promise<boolean> {
  return serialised(async () => {
    const entries = await readLog();
    return write(entries.filter((e) => e.observationId !== observationId));
  });
}

export async function forgetAll(): Promise<boolean> {
  return serialised(async () => {
    try {
      await AsyncStorage.removeItem(STORAGE_KEY);
      return true;
    } catch {
      return false;
    }
  });
}

/**
 * Strip the locations, keeping the observations.
 *
 * Where someone forages is the most sensitive thing in this file and the part
 * they are most likely to want gone without losing the rest. It is a separate
 * control because "delete my history" and "stop recording where I was" are
 * different requests.
 *
 * Any future sync must coarsen coordinates rather than send these: a patch is
 * findable from one accurate fix.
 */
export async function forgetPlaces(): Promise<boolean> {
  return serialised(async () => {
    const entries = await readLog();
    return write(entries.map((e) => (e.place ? { ...e, place: null } : e)));
  });
}

export interface Tally {
  /** Every observation recorded on this device. */
  observations: number;
  /** Observations where the app was willing to NAME a species. */
  named: number;
  /**
   * Distinct species it named. Deliberately NOT shown on the home screen:
   * it reads as a life list of what the user has found, when it is a count
   * of what an unreviewed classifier was confident enough to put a name on.
   * Kept because the two are different questions and the log screen may
   * one day want this one.
   */
  species: number;
  /** Observations where it declined to name one. */
  declined: number;
}

/**
 * The counts the home screen shows.
 *
 * Only a `species` verdict contributes a species, for the same reason
 * `summarise` only names one there: everything else is the app declining,
 * and a `dangerous_group` counted as a find would be two guesses recorded
 * as knowledge. A user's tally must not be able to drift above what the app
 * was actually willing to say.
 *
 * `declined` is counted and shown on purpose. In an app whose whole claim is
 * that it admits when it does not know, the number of times it refused is a
 * feature of the product rather than a failure of it, and hiding it would be
 * the same flattery as a dangerous_group row that names a species.
 */
export function tally(entries: Observation[]): Tally {
  const seen = new Set<string>();
  let declined = 0;
  for (const entry of entries) {
    const top = entry.verdict === 'species' ? entry.candidates[0] : undefined;
    if (top?.speciesKey) seen.add(top.speciesKey);
    else declined += 1;
  }
  return {
    observations: entries.length,
    named: entries.length - declined,
    species: seen.size,
    declined,
  };
}
