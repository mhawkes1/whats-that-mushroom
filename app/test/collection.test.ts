/**
 * The card ladder, before any screen depends on it.
 *
 * The first test is the only one that is a safety rule rather than a design
 * choice, and it is first deliberately: a `dangerous_group` observation must
 * never put a species on the card wall, because `summarise()` already refuses
 * to put one on the history row for the same entry. Two surfaces disagreeing
 * about what the app said is how a refusal quietly becomes a name.
 */
import { describe, expect, it } from 'vitest';

import {
  type Logged, type Tier, TIERS, collect, evidenceOf, isEvidenced,
  liftedARefusal, metresBetween, tierOf, DIFFERENT_PLACE_M,
} from '../src/lib/collection';

const DAY = 86_400_000;
const SHROPSHIRE = { latitude: 52.707, longitude: -2.754 };
const FAR = { latitude: 52.760, longitude: -2.754 };   // ~5.9 km north
const NEXT_FIELD = { latitude: 52.708, longitude: -2.754 }; // ~110 m

let n = 0;
const entry = (over: Partial<Logged> = {}): Logged => ({
  observationId: `obs-${++n}`,
  recordedAt: Date.UTC(2026, 9, 1),
  photos: { top: 'a.jpg' },
  place: SHROPSHIRE,
  answers: {},
  verdict: 'species',
  candidates: [{ speciesKey: 'clitocybe-nebularis' }],
  ...over,
});

describe('a refusal never awards a species card', () => {
  it('gives no species any tier from a dangerous_group observation', () => {
    const c = collect([entry({
      verdict: 'dangerous_group',
      deadlyInPlay: true,
      candidates: [{ speciesKey: 'clitocybe-nebularis' },
                   { speciesKey: 'clitocybe-rivulosa' }],
    } as Partial<Logged>)]);
    expect(Object.keys(c.species)).toEqual([]);
    expect(tierOf(c, 'clitocybe-nebularis')).toBe('unseen');
    expect(tierOf(c, 'clitocybe-rivulosa')).toBe('unseen');
  });

  it('awards the pair instead, when the API says which two', () => {
    const c = collect([entry({
      verdict: 'dangerous_group',
      dangerousPair: ['clitocybe-rivulosa', 'clitocybe-nebularis'],
    })]);
    expect(Object.keys(c.pairs)).toEqual(['clitocybe-nebularis|clitocybe-rivulosa']);
    expect(c.pairs['clitocybe-nebularis|clitocybe-rivulosa'].species)
      .toEqual(['clitocybe-nebularis', 'clitocybe-rivulosa']);
  });

  it('accrues no pair at all until the API returns one', () => {
    // The pair lives in the prose of `detail` today. Guessing it from the
    // candidate list would mean inventing a lookalike graph on the client.
    const c = collect([entry({ verdict: 'dangerous_group' })]);
    expect(c.pairs).toEqual({});
  });

  it('ignores an out-of-scope observation entirely', () => {
    expect(collect([entry({ verdict: 'out_of_scope' })]).species).toEqual({});
  });
});

describe('only the leading candidate counts', () => {
  it('does not award cards to the rest of the list', () => {
    const c = collect([entry({
      candidates: [{ speciesKey: 'a' }, { speciesKey: 'b' }, { speciesKey: 'c' }],
    })]);
    expect(Object.keys(c.species)).toEqual(['a']);
  });
});

describe('the rungs', () => {
  it('one photograph and nothing else is Seen', () => {
    expect(tierOf(collect([entry()]), 'clitocybe-nebularis')).toBe('seen');
  });

  it.each([
    ['a second view', { photos: { top: 'a.jpg', underside: 'b.jpg' } }],
    ['two answers', { answers: { ring: 'No ring', habitat: 'Beech' } }],
    ['a spore print', { answers: { spore_print_colour: 'White or cream' } }],
  ])('%s is Evidenced', (_label, over) => {
    expect(tierOf(collect([entry(over)]), 'clitocybe-nebularis')).toBe('evidenced');
  });

  it('one answer on its own is not enough', () => {
    const c = collect([entry({ answers: { ring: 'No ring' } })]);
    expect(tierOf(c, 'clitocybe-nebularis')).toBe('seen');
  });

  it('lifting a refusal is Resolved', () => {
    const c = collect([entry({
      initialVerdict: 'uncertain',
      verdict: 'species',
      answers: { ring: 'No ring', habitat: 'Beech' },
    })]);
    expect(tierOf(c, 'clitocybe-nebularis')).toBe('resolved');
  });

  it('lifting a DANGEROUS refusal counts too, once it ends on a species', () => {
    const c = collect([entry({ initialVerdict: 'dangerous_group', verdict: 'species' })]);
    expect(tierOf(c, 'clitocybe-nebularis')).toBe('resolved');
  });

  it('an observation that was never a refusal is not Resolved', () => {
    const c = collect([entry({
      initialVerdict: 'species',
      answers: { ring: 'No ring', habitat: 'Beech' },
    })]);
    expect(tierOf(c, 'clitocybe-nebularis')).toBe('evidenced');
  });
});

describe('an entry that cannot prove a lift does not claim one', () => {
  it('caps at Evidenced when initialVerdict is missing', () => {
    // Every entry saved before the field exists is in this state. Unknowable
    // is not yes, and under-claiming is the right direction here.
    const c = collect([entry({
      answers: { ring: 'No ring', habitat: 'Beech' },   // no initialVerdict
    })]);
    expect(tierOf(c, 'clitocybe-nebularis')).toBe('evidenced');
    expect(liftedARefusal(entry())).toBe(false);
  });
});

describe('Found again needs a different day AND somewhere else', () => {
  const lift = (over: Partial<Logged>) =>
    entry({ initialVerdict: 'uncertain', verdict: 'species', ...over });

  it('is earned by two lifts, days apart, miles apart', () => {
    const c = collect([
      lift({ recordedAt: Date.UTC(2026, 9, 1), place: SHROPSHIRE }),
      lift({ recordedAt: Date.UTC(2026, 9, 20), place: FAR }),
    ]);
    expect(tierOf(c, 'clitocybe-nebularis')).toBe('found-again');
  });

  it('is not earned twice in one day', () => {
    const t = Date.UTC(2026, 9, 1);
    const c = collect([
      lift({ recordedAt: t, place: SHROPSHIRE }),
      lift({ recordedAt: t + 3600_000, place: FAR }),
    ]);
    expect(tierOf(c, 'clitocybe-nebularis')).toBe('resolved');
  });

  it('is not earned in the same wood on two Sundays', () => {
    const c = collect([
      lift({ recordedAt: Date.UTC(2026, 9, 1), place: SHROPSHIRE }),
      lift({ recordedAt: Date.UTC(2026, 9, 8), place: NEXT_FIELD }),
    ]);
    expect(metresBetween(SHROPSHIRE, NEXT_FIELD)).toBeLessThan(DIFFERENT_PLACE_M);
    expect(tierOf(c, 'clitocybe-nebularis')).toBe('resolved');
  });

  it('is not earned when a location is missing, because that proves nothing', () => {
    const c = collect([
      lift({ recordedAt: Date.UTC(2026, 9, 1), place: null }),
      lift({ recordedAt: Date.UTC(2026, 9, 20), place: FAR }),
    ]);
    expect(tierOf(c, 'clitocybe-nebularis')).toBe('resolved');
  });
});

describe('invariants', () => {
  it('never moves a card down a rung as more observations arrive', () => {
    const log: Logged[] = [
      entry({ recordedAt: Date.UTC(2026, 9, 1),
              initialVerdict: 'uncertain', verdict: 'species', place: SHROPSHIRE }),
      entry({ recordedAt: Date.UTC(2026, 9, 20),
              initialVerdict: 'uncertain', verdict: 'species', place: FAR }),
      entry({ recordedAt: Date.UTC(2026, 9, 25) }),        // a lone snapshot
      entry({ recordedAt: Date.UTC(2026, 9, 26), verdict: 'group' }),
    ];
    let floor = -1;
    for (let i = 1; i <= log.length; i++) {
      const tier = tierOf(collect(log.slice(0, i)), 'clitocybe-nebularis');
      const rung = TIERS.indexOf(tier);
      expect(rung, `fell back to ${tier} after ${i} observations`)
        .toBeGreaterThanOrEqual(floor);
      floor = rung;
    }
  });

  it('keeps the best evidence across observations, not the latest', () => {
    const c = collect([
      entry({ answers: { spore_print_colour: 'White or cream' } }),
      entry({ photos: { top: 'a.jpg' }, answers: {} }),
    ]);
    expect(c.species['clitocybe-nebularis'].best.sporePrint).toBe(true);
    expect(c.species['clitocybe-nebularis'].observations).toBe(2);
  });

  it('counts evidence per observation, not pooled across them', () => {
    // One answer on Monday and one on Friday is not a well-evidenced find.
    const c = collect([
      entry({ recordedAt: Date.UTC(2026, 9, 1), answers: { ring: 'No ring' } }),
      entry({ recordedAt: Date.UTC(2026, 9, 5), answers: { habitat: 'Beech' } }),
    ]);
    expect(tierOf(c, 'clitocybe-nebularis')).toBe('seen');
  });
});

describe('helpers', () => {
  it('counts views, answers and the print', () => {
    const e = evidenceOf(entry({
      photos: { top: 'a.jpg', side: 'b.jpg' },
      answers: { ring: 'No ring', spore_print_colour: 'White or cream' },
    }));
    expect(e).toEqual({ views: 2, answers: 2, sporePrint: true });
    expect(isEvidenced(e)).toBe(true);
  });

  it('does not count a spore print the user skipped', () => {
    const e = evidenceOf(entry({ answers: { spore_print_colour: '' } }));
    expect(e.sporePrint).toBe(false);
  });
});
