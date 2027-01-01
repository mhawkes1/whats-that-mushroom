/**
 * The four photo slots, and the one that is captured but never transmitted.
 *
 * The stem base got a slot on 2027-01-01. It had none before: it was asked
 * about three screens later as the `volva` question, by which time the
 * mushroom had usually been cut at ground level and the evidence thrown
 * away. `characters.py` calls that check "the single most important in
 * mushroom foraging", so the instruction has to reach the user before the
 * knife does.
 *
 * It is deliberately NOT sent to `/identify`, and that is the part worth
 * pinning, because wiring it in looks like an obvious improvement and is
 * not one. `predict_views` averages views in probability space, so every
 * picture added pulls the ranking toward whatever that picture looks like
 * -- and a close-up of a muddy stem base is not something a model trained
 * on whole mushrooms can read. The day somebody measures what it does to
 * risk-weighted error, this test is the thing to change, on purpose.
 */
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

import { describe, expect, it } from 'vitest';

const ROOT = resolve(__dirname, '..');
const read = (f: string) => readFileSync(resolve(ROOT, f), 'utf8');

describe('the capture screen asks for four views', () => {
  const capture = read('src/screens/CaptureScreen.tsx');

  it.each(['top', 'side', 'underside', 'base'])('has a %s slot', (key) => {
    expect(capture).toContain(`key: '${key}'`);
  });

  it('keeps every slot but the cap optional', () => {
    // Making the rest mandatory trains people to photograph anything at all
    // to get past the screen, and a photograph taken to satisfy a form is
    // worse than none.
    expect(capture.match(/required: true/g) ?? []).toHaveLength(1);
  });

  it('tells the user not to cut the base off, at the moment they would', () => {
    const hint = capture.match(/key: 'base',[\s\S]*?hint: '([^']+)'/)?.[1] ?? '';
    expect(hint.toLowerCase()).toContain('do not cut');
    expect(hint.toLowerCase()).toMatch(/lever|out/);
  });
});

describe('the base photograph is stored but not sent', () => {
  const api = read('src/lib/api.ts');

  it.each(['side', 'underside'])('sends the %s view', (view) => {
    expect(api).toContain(`appendPhoto(form, '${view}', views.${view})`);
  });

  it('never appends the base to the identify request', () => {
    expect(api).not.toContain("appendPhoto(form, 'base'");
  });

  it('says why, where somebody would otherwise add it', () => {
    expect(api).toMatch(/base.{0,80}deliberately not sent/s);
  });

  it('still carries it on the type, so the log and the UI can hold it', () => {
    expect(api).toMatch(/base\?: string/);
  });
});

describe('the rest of the client carries it through', () => {
  it('stores it on an observation', () => {
    expect(read('src/lib/observationLog.ts')).toContain('base?: string');
  });

  it('replays it when an observation is reopened', () => {
    // Not for the classifier -- reopen passes the whole view set, and
    // `identify` drops the base at the point of sending.
    expect(read('src/lib/reopen.ts')).toContain('base: entry.photos.base');
  });

  it('counts it as a view when weighing evidence', () => {
    expect(read('src/lib/collection.ts')).toContain('entry.photos.base');
  });
});
