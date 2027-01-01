import React from 'react';
import { Image, Pressable, StyleSheet, Text, View } from 'react-native';

import { Question } from '../lib/api';
import { theme } from '../lib/theme';

const EFFORT_LABEL: Record<Question['effort'], string> = {
  instant: 'Look now',
  minutes: 'A few minutes',
  hours: 'Takes hours',
};

/**
 * A single diagnostic question.
 *
 * The `rationale` and `how` fields are always shown. Explaining why a question
 * is being asked, and how to answer it, is what separates this from a quiz --
 * and it is how the app teaches rather than merely pronounces.
 *
 * `evidence` is the user's own photograph of the part being asked about, and
 * it matters more than it looks. A question is often answered hours or days
 * after the find -- a spore print takes two to twelve, a log entry reopens
 * weeks later -- and by then the mushroom is gone. Without it the user
 * answers the most consequential questions in the app from memory, holding
 * the evidence in their pocket unshown.
 */
export function QuestionCard({
  question,
  onAnswer,
  onGuide,
  evidence,
  disabled = false,
}: {
  question: Question;
  onAnswer: (answer: string) => void;
  /** Offered when the app can walk the user through obtaining the evidence. */
  onGuide?: () => void;
  /** The user's own photograph of the part in question, where they took one. */
  evidence?: { uri: string; label: string } | null;
  disabled?: boolean;
}) {
  const critical = Boolean(question.safety_note);

  return (
    <View style={[styles.card, critical && styles.criticalCard]}>
      <View style={styles.headerRow}>
        <Text style={[styles.label, critical && { color: theme.colour.danger }]}>
          {question.label.toUpperCase()}
        </Text>
        <Text style={styles.effort}>{EFFORT_LABEL[question.effort]}</Text>
      </View>

      <Text style={styles.prompt}>{question.prompt}</Text>
      <Text style={styles.rationale}>{question.rationale}</Text>

      {question.safety_note ? (
        <View style={styles.safetyBox}>
          <Text style={styles.safetyText}>{question.safety_note}</Text>
        </View>
      ) : null}

      <Text style={styles.how}>{question.how}</Text>

      {evidence ? (
        <View style={styles.evidence}>
          <Image
            source={{ uri: evidence.uri }}
            style={styles.evidencePhoto}
            accessible
            accessibilityLabel={evidence.label}
          />
          <Text style={styles.evidenceLabel}>{evidence.label}</Text>
        </View>
      ) : null}

      {onGuide ? (
        <Pressable
          style={styles.guide}
          onPress={onGuide}
          disabled={disabled}
          accessibilityRole="button"
        >
          <Text style={styles.guideText}>Walk me through it</Text>
        </Pressable>
      ) : null}

      <View style={styles.options}>
        {question.options.map((option) => (
          <Pressable
            key={option}
            onPress={() => onAnswer(option)}
            disabled={disabled}
            style={({ pressed }) => [
              styles.option,
              pressed && styles.optionPressed,
              disabled && styles.optionDisabled,
            ]}
            accessibilityRole="button"
          >
            <Text style={styles.optionText}>{option}</Text>
          </Pressable>
        ))}
      </View>

      <Pressable
        onPress={() => onAnswer('')}
        disabled={disabled}
        accessibilityRole="button"
        // Spelled out rather than left to the glyph-free label: "skip this"
        // read aloud on its own does not say what is being skipped, and this
        // is the control that keeps a user from guessing.
        accessibilityLabel={`I can't tell. Skip the question about ${question.label.toLowerCase()}.`}
      >
        <Text style={styles.skip}>I can't tell / skip this</Text>
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  evidence: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: theme.spacing(1.5),
    marginTop: theme.spacing(1.5),
  },
  // A real height rather than `aspectRatio`: on React Native Web an <Image>
  // sizes itself from its source unless a dimension stops it, and the ratio
  // is ignored. Same fault as the masthead and the Learn cards.
  evidencePhoto: {
    width: 76,
    height: 76,
    borderRadius: theme.radius.sm,
    backgroundColor: theme.colour.surfaceRaised,
  },
  evidenceLabel: {
    flex: 1,
    fontSize: theme.font.small,
    color: theme.colour.textMuted,
  },
  card: {
    backgroundColor: theme.colour.surface,
    borderRadius: theme.radius.lg,
    padding: theme.spacing(2.5),
    gap: theme.spacing(1.25),
    borderWidth: 1,
    borderColor: theme.colour.border,
  },
  criticalCard: { borderColor: theme.colour.danger, borderWidth: 2 },
  headerRow: { flexDirection: 'row', justifyContent: 'space-between' },
  label: {
    fontSize: theme.font.tiny,
    fontWeight: '800',
    letterSpacing: 0.8,
    color: theme.colour.accent,
  },
  effort: { fontSize: theme.font.tiny, color: theme.colour.textFaint },
  prompt: {
    fontSize: theme.font.heading,
    color: theme.colour.text,
    fontWeight: '600',
    lineHeight: 26,
  },
  rationale: {
    fontSize: theme.font.small,
    color: theme.colour.confident,
    lineHeight: 20,
  },
  safetyBox: {
    backgroundColor: theme.colour.dangerSurface,
    borderRadius: theme.radius.sm,
    padding: theme.spacing(1.5),
  },
  safetyText: {
    fontSize: theme.font.small,
    color: theme.colour.text,
    lineHeight: 20,
  },
  how: {
    fontSize: theme.font.small,
    color: theme.colour.textMuted,
    lineHeight: 20,
  },
  guide: {
    backgroundColor: theme.colour.accent,
    borderRadius: theme.radius.md,
    paddingVertical: theme.spacing(1.5),
    alignItems: 'center',
  },
  guideText: {
    fontSize: theme.font.body,
    fontWeight: '700',
    color: theme.colour.onAccent,
  },
  options: { gap: theme.spacing(1), marginTop: theme.spacing(0.5) },
  option: {
    backgroundColor: theme.colour.surfaceRaised,
    borderRadius: theme.radius.md,
    paddingVertical: theme.spacing(1.75),
    paddingHorizontal: theme.spacing(2),
  },
  optionPressed: { backgroundColor: theme.colour.border },
  optionDisabled: { opacity: 0.4 },
  optionText: { fontSize: theme.font.body, color: theme.colour.text },
  skip: {
    fontSize: theme.font.small,
    color: theme.colour.textFaint,
    textAlign: 'center',
    paddingVertical: theme.spacing(1),
  },
});
