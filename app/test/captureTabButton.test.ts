/**
 * The raised camera button in the tab bar.
 *
 * vitest cannot drive the RN renderer, so these read the source -- the same
 * arrangement as `emergencyRoute.test.ts` and `masthead.test.ts`, and for the
 * same reason: the things worth pinning here are decisions, not pixels.
 */
import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

const read = (p: string) => readFileSync(join(__dirname, '..', p), 'utf8');
const button = read('src/components/CaptureTabButton.tsx');
const app = read('App.tsx');

describe('the centre button', () => {
  it('is the Observe tab, not a control of its own', () => {
    // A `tabBarButton` stays a TAB: same navigation, same selected state,
    // same back behaviour. A floating control beside the bar would be a
    // second way to reach one screen, and the two would drift.
    expect(app).toMatch(/name="Observe"[\s\S]{0,400}tabBarButton/);
    expect(app).toContain('<CaptureTabButton {...props} />');
  });

  it('does NOT open the camera', () => {
    // The one place this deliberately differs from the apps it is copied
    // from. A shutter button teaches one-photo capture, and the measurement
    // says every extra view is worth real accuracy; it would also skip the
    // only screen carrying "do not cut it at ground level".
    expect(button).not.toMatch(/launchCamera|ImagePicker|requestCamera/);
  });

  it('keeps the word Observe', () => {
    // "Identify" promises an answer, which is the one thing this app will
    // not guarantee -- the reasoning that ruled out FungID when it was named.
    expect(button).toMatch(/>Observe</);
    expect(button).not.toMatch(/>(Identify|Log|Scan)</);
  });

  it('puts onAccent on the filled circle, never text', () => {
    const glyph = button.match(/<Ionicons[^>]*name="camera"[^>]*\/>/s)?.[0] ?? '';
    expect(glyph).toContain('theme.colour.onAccent');
    expect(glyph).not.toContain('theme.colour.text');
  });

  it('declares an accessibilityRole and says what it does', () => {
    // Every Pressable needs a role or it is readable but not announced as
    // activatable. The label carries the verb because the visible word is a
    // noun.
    expect(button).toMatch(/accessibilityRole="button"/);
    expect(button).toMatch(/accessibilityLabel="Observe\. Start a new observation\."/);
  });

  it('breaks the bar line, and the bar does not clip it', () => {
    expect(button).toMatch(/marginTop: -\d+/);
    expect(app).toMatch(/overflow: 'visible'/);
  });

  it('keeps the label aligned with the two either side', () => {
    // Measured in the running client at 390x844: the navigator's own labels
    // sit at y=832 ending exactly on the viewport's bottom edge. At
    // theme.font.tiny with a positive marginTop this one sat at y=838 and
    // 9pt of it fell off the screen -- invisible to every test here, because
    // vitest cannot render a tab bar.
    //
    // So this pins the shape of the fix rather than the pixels: an explicit
    // size matching the navigator's own, and a negative offset. Restoring
    // theme.font.tiny "for consistency" is exactly what would break it.
    const label = button.match(/label:\s*\{[^}]*\}/s)?.[0] ?? '';
    expect(label).toMatch(/fontSize: 10/);
    expect(label).toMatch(/marginTop: -\d+/);
    expect(label).not.toMatch(/theme\.font\./);
  });

  it('uses no colour literal', () => {
    // theme.test.ts enforces this across the app; pinned here too because
    // this component sits on every screen.
    expect(button).not.toMatch(/#[0-9a-fA-F]{3,8}\b|rgba?\(/);
  });
});
