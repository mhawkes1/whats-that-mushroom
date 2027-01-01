/**
 * The raised camera button in the middle of the tab bar.
 *
 * Every app of this kind puts one here -- PictureMushroom, the bird loggers,
 * all of them -- because the thing the app is for should not be one of three
 * equal glyphs. `Observe` was already the middle tab and the initial route;
 * what it lacked was weight.
 *
 * IT DOES NOT OPEN THE CAMERA, and that is the one place this deliberately
 * differs from the apps it is copied from. In those, the centre button is a
 * shutter: one tap, one photograph, one entry. Here it navigates to the
 * capture screen, for two reasons that are this project's own.
 *
 * First, measured: the classifier is handed every view, and averaging them
 * is worth 6.9 points of top-1 -- +5.2 at two views, +7.6 at three, +8.7 at
 * four (`scripts/view_gain.py`). A shutter button teaches one-photo capture
 * at exactly the moment the evidence says the opposite.
 *
 * Second, the stem base slot carries an instruction -- "do not cut it at
 * ground level, lever the whole thing out" -- and `characters.py` calls that
 * check the single most important in mushroom foraging. It has to reach the
 * user BEFORE the knife does, which makes it a capture-screen job. A button
 * that goes straight to the shutter skips the only screen that sentence
 * lives on.
 *
 * The label stays "Observe" rather than "Identify" or "Log". Identify
 * promises an answer, which is the one thing this app will not guarantee --
 * the same reasoning that ruled out FungID and Mushroom Finder when the app
 * was named. Observe is accurate whether or not it ends in a name.
 */

import React from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import type { BottomTabBarButtonProps } from '@react-navigation/bottom-tabs';
import { theme } from '../lib/theme';

/** The circle's diameter. Large enough to read as the primary action. */
export const CAPTURE_BUTTON_SIZE = 62;

// The navigator's own prop type rather than a hand-written one: a custom
// `tabBarButton` is handed the press handler and the selected state by the
// library, and restating their shapes is how the two drift.
export function CaptureTabButton({
  onPress,
  accessibilityState,
}: BottomTabBarButtonProps) {
  const focused = accessibilityState?.selected ?? false;
  return (
    <Pressable
      style={styles.wrap}
      onPress={onPress}
      accessibilityRole="button"
      // The visible word is "Observe"; what the control DOES is open a new
      // observation. A screen reader gets both rather than the noun alone.
      accessibilityLabel="Observe. Start a new observation."
      accessibilityState={{ selected: focused }}
    >
      <View style={styles.circle}>
        {/* `onAccent`, never `text`. A glyph on a filled control borrowing a
            colour that happened to suit the old ground is the October
            cream-on-cream fault, and this one sits on every screen. */}
        <Ionicons name="camera" size={30} color={theme.colour.onAccent} />
      </View>
      <Text style={[styles.label, focused && styles.labelFocused]}>Observe</Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  wrap: { flex: 1, alignItems: 'center', justifyContent: 'flex-start' },
  circle: {
    width: CAPTURE_BUTTON_SIZE,
    height: CAPTURE_BUTTON_SIZE,
    borderRadius: CAPTURE_BUTTON_SIZE / 2,
    backgroundColor: theme.colour.accent,
    alignItems: 'center',
    justifyContent: 'center',
    // Lifted so it breaks the bar's top line -- the whole point of the
    // pattern. The ring is the bar's own ground, so the circle reads as cut
    // out of it rather than floating on top.
    marginTop: -22,
    borderWidth: 4,
    borderColor: theme.colour.surface,
  },
  // Measured in the running client at 390x844, not guessed. The navigator
  // draws its own labels at y=832 ending exactly on the viewport's bottom
  // edge; at theme.font.tiny with marginTop 2 this one sat at y=838 and 9pt
  // of it fell off the screen. 10 is the navigator's own default size, which
  // is why it is a number here rather than a token -- the job is to match
  // the two labels either side of it.
  label: { fontSize: 10, lineHeight: 12, color: theme.colour.textMuted, marginTop: -4 },
  labelFocused: { color: theme.colour.accent },
});
