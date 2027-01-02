import React from 'react';
import { Image, StyleSheet, Text, View } from 'react-native';

import { theme } from '../lib/theme';

/**
 * The name, in one place.
 *
 * Was "What's That Mushroom?", the book's title, until 2026-10-27. Martin's
 * call: the book keeps that name and the app takes its own.
 *
 * *Funga* is the fungal counterpart to flora and fauna -- the fungal
 * community of a place. It was proposed in the mycological literature around
 * 2018 and there has been an active campaign since, the IUCN among its
 * backers, to make "fauna, flora and funga" standard in conservation
 * writing. Two things recommended it over the alternatives. It fits under an
 * icon: five characters against twenty, where a home screen truncates at
 * about twelve. And it promises nothing -- every other candidate on the list
 * (FungID, MycoID, Fungi Finder) said "we will tell you what this is", which
 * is the one thing this app refuses to do, so the name would have needed
 * walking back on the first screen it appeared on.
 *
 * What it does not do is tell a beginner what the app is for, which is what
 * the tagline and the store subtitle are now carrying. Change this string
 * and the tagline below and the app is renamed; nothing else in the client
 * reads either of them, though `app.json` carries the home screen label
 * separately and has to be changed with it.
 */
export const APP_NAME = 'Funga';

/**
 * The tagline's initials spell the name, and that is deliberately NOT
 * announced anywhere in the app.
 *
 * `Funga` is a real word -- the fungal counterpart to flora and fauna -- and
 * being a real word is the whole reason it beat FungID and Mushroom Finder:
 * it reads, to the exact people whose review is blocking release, as someone
 * who has read their literature. A masthead that says "FUNGA stands for"
 * throws that away, because it tells a mycologist the name was built out of
 * the sentence rather than taken from their field. So the initials are a
 * thing to notice, never a thing to explain.
 *
 * It replaced "I'll tell you when I can't tell." on 2027-01-02, and the
 * reason is that the note above was describing a job the old line did not
 * do. The tagline exists because `Funga` tells a beginner nothing about
 * mushrooms -- and the old tagline did not mention them either. It carried
 * the *thesis*, not the *subject*; what actually rescued the screen was the
 * "Photograph a mushroom" button further down. This one names the subject in
 * its first word, which is what the comment always claimed.
 *
 * Martin's steer was to get off the refusal for one screen: every other line
 * in the app is about what it will not do, and five of those on the first
 * screen is a posture rather than a product. The first-person line is not
 * lost -- the thesis panel below still states the three claims, and the
 * Learn index is written in the same voice.
 *
 * **`Named` was rejected at N**, and that is the constraint to remember if
 * this is ever rewritten. The home screen dropped its `named` tile in
 * November because *named* claims a NAMER and there isn't one: there is a
 * classifier on an unreviewed label space. Reinstating the word here would
 * undo that, in larger type. `Gathered` goes at G for the adjacent reason --
 * gathering is picking, and picking is a meal.
 */
const TAGLINE = 'Fungi Unnoticed, Now Given Attention';

/**
 * The front page's masthead.
 *
 * **A photograph came back on 2026-10-31, and it is deliberately not of a
 * mushroom.** The one that was here until 2026-09-29 was the book cover: a
 * cep, filling the frame, lit like a portrait. That is the composition every
 * foraging app opens with, and on this app it is an implication -- a prize
 * edible presented as the first thing you see, by the one product whose
 * whole claim is that it will not tell you what is safe to eat. It makes no
 * claim and breaks no rule, and it says the wrong thing.
 *
 * This is a sphagnum bank from one of Martin's own frames, cropped from the
 * third of it with no fruiting body in it at all. Woodland is what the
 * screen should have been saying; the mushroom is the user's job, not the
 * masthead's.
 *
 * **The darkening is baked into the asset, not applied here.** The band
 * carries cream text, and a filter applied at render time is a second thing
 * that has to arrive. On a slow decode the photograph can paint before the
 * overlay does, and for that frame the title is cream on sunlit moss --
 * the one state this image must never be in. `scripts/build_masthead.py`
 * ships it dark, so the worst case is a dark band with no text yet.
 *
 * **The scrim is `mastheadScrim` and the text is `onAccent`.** The second
 * half of that is the existing rule and is not negotiable: what sits under
 * a scrim is a photograph, so it is not themed and cannot be reasoned about
 * from the palette, which is why text on it is `onAccent` and never `text`.
 *
 * The first half is new and is a deliberate trade. This used to be
 * `photoScrim` at 0.62, with the asset dimmed to 0.92 on top of that, for a
 * worst case of 8.3:1 -- and moss that read as dark woodland rather than as
 * the sphagnum in the frame. Martin was shown the same crop at four depths
 * with the worst case against each and chose the brightest, 2026-11-03.
 *
 * So the asset is now undimmed and the scrim is 0.30, and **the worst case
 * is 2.7:1 on the brightest tuft a letter can land on** -- under AA, and
 * under the 3:1 that large text gets. That number is the cost and it is
 * written here rather than softened: a single bright tuft under the tagline
 * is the failure, not the mean.
 *
 * `textHalo` is what carries the lettering at that depth. A contrast ratio
 * scores ink against one background colour; a letter edged in near black
 * against a bright tuft is legible in a way the ratio cannot see. It is a
 * mitigation, not a defence, and if this is ever revisited the lever is the
 * scrim token.
 *
 * **`photoScrim` keeps its 0.62 and keeps the spore print screen.** The
 * photograph under THAT one is the user's, could be a white card in
 * sunlight, and has never been measured because it cannot be. Splitting the
 * token is what kept this change out of that flow.
 *
 * **The mark is a PNG because the client has no SVG renderer**, and adding
 * one to draw two curves would be a dependency for a decoration. It is
 * generated from the same path data the launcher icons come from, so the
 * two cannot drift.
 *
 * **This lives on Home and not on the working screen.** Most apps do not
 * name themselves on the screen you use, because you tapped the icon four
 * seconds ago. The cost here was specific: "Funga" tells a beginner nothing
 * about mushrooms, and the tagline was written to carry exactly that. On
 * Home, "what is this app" is the question being asked, so the masthead
 * earns its space.
 *
 * **The emergency route is NOT here.** It was, from the book cover onwards,
 * because it is the one control that must never need a scroll. Martin
 * dropped it from the header on 2026-10-29: Home carries it as a plain
 * button, and on 2026-11-21 he moved that button to the foot of Home as
 * well. Restoring a photograph to this component is
 * exactly the kind of change that cost the app its panic button last time.
 * It did not this time, and `emergencyRoute.test.ts` is what holds that
 * line rather than this comment.
 */
export function AppHeader() {
  return (
    <View style={styles.header}>
      <Image
        source={require('../../assets/masthead.jpg')}
        style={styles.photo}
        resizeMode="cover"
        // Decorative. The name is read out by the title below it, and a
        // screen reader announcing "photograph of moss" before the app's
        // own name is noise.
        accessible={false}
        accessibilityElementsHidden
        importantForAccessibility="no"
      />
      <View style={styles.scrim} />

      <View style={styles.block}>
        <Image
          source={require('../../assets/mark-cream.png')}
          style={styles.mark}
          resizeMode="contain"
          accessible={false}
          accessibilityElementsHidden
          importantForAccessibility="no"
        />
        <Text style={styles.title} allowFontScaling={false}>
          {APP_NAME}
        </Text>
        <View style={styles.rule} />
        <Text style={styles.tagline}>{TAGLINE}</Text>
      </View>
    </View>
  );
}

// What makes cream readable over a 0.30 scrim. Offset as well as radius:
// a radius alone is a symmetrical glow that a bright tuft swallows, where
// an offset leaves a hard edge under each stroke. Applied to both pieces of
// type rather than only the tagline -- the title is 30px serif, which still
// misses the 3:1 large text gets.
const halo = {
  textShadowColor: theme.colour.textHalo,
  textShadowOffset: { width: 0, height: 1 },
  textShadowRadius: 5,
} as const;

const styles = StyleSheet.create({
  // Full bleed. HomeScreen insets its content by spacing(3) and the masthead
  // is the one block that should touch the edges, so it pulls back out by
  // exactly that much. A band with a margin reads as a card about the app
  // rather than as the top of it.
  header: {
    // Must equal `HEADER_HEIGHT_PT` in `scripts/build_masthead.py`. The two
    // disagreed for several days -- the asset was cut at 306/132 and the
    // container was 306x150 -- so `cover` threw about 12% off the sides and
    // the masthead shipped more zoomed than anything that had been measured.
    // `masthead.test.ts` reads both and refuses a mismatch.
    //
    // 132 matches the band in every comparison sheet Martin has judged.
    // The mismatch above is why the app looked more zoomed than the sheets
    // did: at 150 against an asset cut for 132, `cover` kept the height and
    // cropped the width.
    height: 132,
    marginHorizontal: -theme.spacing(3),
    marginTop: -theme.spacing(3),
    overflow: 'hidden',
    alignItems: 'center',
    justifyContent: 'center',
  },
  // `width: '100%', height: '100%'` rather than the `width: undefined,
  // height: undefined` idiom that was here until 2026-11-08.
  //
  // That idiom exists to stop a native <Image> sizing itself to its source.
  // On React Native Web it does the opposite: the element kept the asset's
  // intrinsic box -- measured in the running client at **1200x406** inside
  // a 390x132 header -- so `overflow: hidden` was showing a corner of the
  // photograph at roughly 3x, and `resizeMode="cover"` never got to do
  // anything. The masthead had never once been displayed as composed in a
  // browser, which also means every contrast figure measured off the ASSET
  // described an image the app was not showing.
  //
  // Found by reading the element's own box out of the DOM after three
  // rounds of re-cropping failed to change what appeared on screen. The
  // lesson is the one this project keeps relearning: measure the thing the
  // client renders, not the thing you generated.
  photo: { ...StyleSheet.absoluteFillObject, width: '100%', height: '100%' },
  // The masthead's own scrim, not `photoScrim`. See the note above: that
  // one covers a photograph nobody has seen and stays dark.
  scrim: { ...StyleSheet.absoluteFillObject, backgroundColor: theme.colour.mastheadScrim },

  block: { alignItems: 'center', paddingHorizontal: theme.spacing(2) },
  mark: { width: 44, height: 44 },
  title: {
    fontFamily: theme.cover.display,
    fontSize: 30,
    lineHeight: 36,
    marginTop: theme.spacing(0.5),
    // Over a photograph, never `text`. See the note on `mastheadScrim`.
    color: theme.colour.onAccent,
    ...halo,
  },
  // What is left of the book's rule. It was the gold until the masthead went
  // over a photograph, where gold at 3.9:1 against the scrimmed moss was the
  // faintest thing on the screen. Cream is the same gesture and legible.
  rule: {
    height: 3,
    width: 44,
    backgroundColor: theme.colour.onAccent,
    opacity: 0.85,
    marginTop: theme.spacing(0.75),
    marginBottom: theme.spacing(0.75),
  },
  tagline: {
    fontSize: theme.font.small,
    color: theme.colour.onAccent,
    textAlign: 'center',
    ...halo,
  },
});
