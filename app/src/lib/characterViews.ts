/**
 * Which photograph answers which question.
 *
 * A question is often answered hours or days after the mushroom was found --
 * a spore print takes two to twelve, and a log entry can be reopened weeks
 * later. By then the thing itself is usually gone, and the user's own
 * photographs are the only evidence left. The app held them all along and
 * showed only the cap.
 *
 * `null` means the character is genuinely not in any stored frame: a smell, a
 * taste, a cut face, the trees within ten metres. Showing a photograph that
 * cannot contain the answer is worse than showing none, because it invites
 * somebody to answer from a picture that does not hold it.
 *
 * `server/tests/test_character_views.py` fails when a character exists in
 * `characters.py` and not here, so a new question cannot quietly arrive with
 * no decision made about which view it belongs to.
 */
import type { Views } from './api';

export type ViewKey = keyof Views;

export const VIEW_FOR_CHARACTER: Record<string, ViewKey | null> = {
  // The dug-up base. The check `characters.py` calls the single most
  // important in mushroom foraging, and the one a knife destroys.
  volva: 'base',
  stipe_base: 'base',

  // The whole mushroom standing: stem, ring, proportions, what it emerges
  // from.
  ring: 'side',
  cortina: 'side',
  stipe_presence: 'side',
  stipe_surface: 'side',
  stipe_texture: 'side',
  size: 'side',
  growth_form: 'side',
  substrate: 'side',
  deliquescence: 'side',

  // Turned over.
  gill_attachment: 'underside',
  gill_colour: 'underside',
  gill_spacing: 'underside',
  gill_texture: 'underside',
  gill_type: 'underside',
  hymenium_type: 'underside',
  pore_colour: 'underside',
  cap_attachment: 'underside',

  // From above.
  cap_colour: 'top',
  cap_cuticle: 'top',
  cap_margin: 'top',
  cap_shape: 'top',
  cap_surface: 'top',
  texture: 'top',

  // Not in any photograph anybody took.
  bruising_reaction: null,   // you bruise it and watch
  flesh_colour: null,        // you cut it open
  interior_structure: null,  // you cut it open
  latex_colour: null,        // you break it
  skin_thickness: null,      // you peel it
  smell: null,
  taste: null,
  season: null,              // a date
  habitat: null,             // the trees around you, not the frame
  spore_print_colour: null,  // its own flow, with its own screen
};

/** The photograph that holds the answer, if the user took it. */
export function viewForQuestion(
  characterKey: string,
  views: Views | undefined,
): { uri: string; view: ViewKey } | null {
  const which = VIEW_FOR_CHARACTER[characterKey];
  if (!which || !views) return null;
  const uri = views[which];
  return uri ? { uri, view: which } : null;
}

export const VIEW_LABEL: Record<ViewKey, string> = {
  top: 'your photograph of the cap',
  side: 'your photograph from the side',
  underside: 'your photograph of the underside',
  base: 'your photograph of the stem base',
};
