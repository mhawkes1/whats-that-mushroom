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
 * It was withheld from `/identify` for a day, on a guess that averaging in a
 * close-up of a muddy stem base would dilute the ranking. The guess was
 * wrong and the data to check it was already committed: measured on run
 * five's own test split, over the 3,000 test observations carrying more
 * than one image, averaging every view the observer uploaded lifts top-1
 * from 82.4% to 89.3% -- and the gain GROWS with the number of views rather
 * than fading (+5.2 points at two, +7.6 at three, +8.7 at four), while
 * deadly probability mass barely moves. All four views are sent.
 *
 * `scripts/view_gain.py` reproduces it from committed data in a second.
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

describe('every view reaches the classifier', () => {
  const api = read('src/lib/api.ts');

  it.each(['side', 'underside', 'base'])('sends the %s view', (view) => {
    expect(api).toContain(`appendPhoto(form, '${view}', views.${view})`);
  });

  it('carries the measurement beside the code it justifies', () => {
    // The figure is the whole reason the base is sent. Somebody removing it
    // should have to delete the number that argues for it.
    expect(api).toMatch(/82\.4%.{0,40}89\.3%/s);
  });

  it('still has the type field', () => {
    expect(api).toMatch(/base\?: string/);
  });
});

describe('the server accepts all four', () => {
  const main = readFileSync(
    resolve(__dirname, '../../server/app/main.py'), 'utf8');

  it.each(['side', 'underside', 'base'])('takes %s as an upload', (view) => {
    expect(main).toMatch(new RegExp(`${view}: UploadFile \\| None`));
  });

  it('passes the base through to the classifier', () => {
    expect(main).toContain('_read_photo(base, "stem base")');
  });
});

describe('the question shows the photograph that answers it', () => {
  const card = read('src/components/QuestionCard.tsx');
  const result = read('src/screens/ResultScreen.tsx');

  it('renders the evidence photograph when there is one', () => {
    expect(card).toContain('evidence?: { uri: string; label: string } | null');
    expect(card).toMatch(/evidence \?[\s\S]{0,120}Image/);
  });

  it('gives the photograph a real height, not an aspect ratio', () => {
    // React Native Web sizes an <Image> from its source unless a dimension
    // stops it. The masthead and the Learn cards both learned this.
    expect(card).toMatch(/evidencePhoto:\s*\{[^}]*height:\s*\d+/s);
    expect(card).not.toMatch(/evidencePhoto:\s*\{[^}]*aspectRatio/s);
  });

  it('is fed from the character map rather than a guess in the screen', () => {
    expect(result).toContain('viewForQuestion(nextQuestion.key, views)');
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

describe('a save that failed is not silent', () => {
  const result = read('src/screens/ResultScreen.tsx');

  it('reads what record() reported instead of dropping it', () => {
    // `record` has always returned whether the write succeeded. This screen
    // threw it away, so a failed save showed a verdict, logged nothing, and
    // told nobody -- found when the screenshot script lost its entire log
    // to a localStorage quota while every screen still rendered.
    expect(result).toMatch(/record\([\s\S]{0,400}\)\s*\.then\(\(ok\)\s*=>/);
    expect(result).toContain('setSaved(ok)');
  });

  it('says so on screen', () => {
    expect(result).toMatch(/saved \? null : \(/);
    expect(result).toMatch(/could not save this to your history/);
  });

  it('does not spend the danger colour on it', () => {
    // `danger` means "this could kill you". A storage failure borrowing it
    // is how a warning stops being read.
    const style = result.match(/unsavedText:\s*\{[^}]*\}/s)?.[0] ?? '';
    expect(style).toContain('textMuted');
    expect(style).not.toContain('danger');
  });

  it('makes no claim about the mushroom while reassuring', () => {
    // "What is on this screen is still good" was the first wording, and in
    // THIS app "still good" reads as an edibility verdict.
    const message = result.match(/could not save this[\s\S]{0,260}?</)?.[0] ?? '';
    expect(message).not.toMatch(/\b(still good|fine|safe|ok to)\b/i);
  });

  it('does not tell the reader where to look', () => {
    // "Nothing above is affected" was the second wording, and the notice
    // renders at the TOP of the screen, under the header, with nothing
    // above it at all. Caught by looking at the screenshot. A message that
    // names a direction asserts a layout -- the same fault as an anchored
    // selector, in prose.
    const message = result.match(/could not save this[\s\S]{0,260}?</)?.[0] ?? '';
    expect(message).not.toMatch(/\b(above|below)\b/i);
  });
});
