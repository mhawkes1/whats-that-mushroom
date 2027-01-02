"""The safety layer.

Everything the model produces passes through here before a user sees it.
The rules are deliberately blunt and deliberately conservative, because the
failure mode they guard against is someone being poisoned.

Design rules, in order of precedence:

1. The app never asserts edibility. Not "edible", not "safe", not "choice".
   The word does not appear in any user-facing output path.
2. If a deadly species is plausibly in play, the warning is shown regardless
   of how confident the model is about something else.
3. If the top candidates straddle a known dangerous pair, no species-level
   answer is given at all. The app names the group and asks for the
   character that separates them.
4. Below the calibrated confidence threshold, the app declines to name a
   species. Declining is a correct answer, not a failure.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

from .confusions import ConfusionGraph
from .ood import OodDetector
from .taxonomy_service import TaxonomyService, Toxicity


class Verdict(str, Enum):
    """What the app is willing to tell the user."""

    SPECIES = "species"  # Confident enough to name one species.
    GROUP = "group"  # Genus or group only.
    UNCERTAIN = "uncertain"  # Candidates listed, nothing asserted.
    DANGEROUS_GROUP = "dangerous_group"  # Lethal species plausibly in play.
    OUT_OF_SCOPE = "out_of_scope"  # Probably not in the label space at all.


@dataclass
class Candidate:
    species_key: str
    scientific_name: str
    common_names: list[str]
    confidence: float
    toxicity: str
    genus: str


@dataclass
class SafetyAssessment:
    verdict: Verdict
    headline: str
    detail: str
    candidates: list[Candidate]
    warnings: list[str] = field(default_factory=list)
    # Characters that would most reduce the remaining ambiguity.
    requested_evidence: list[str] = field(default_factory=list)
    deadly_in_play: bool = False
    # The two species a DANGEROUS_GROUP verdict straddled, in the order
    # `detail` names them. None under every other verdict, because under
    # every other verdict there is no pair.
    #
    # This names no species the prose does not already name and adds no
    # claim: both halves are in `candidates` by construction, since
    # `straddles_dangerous_pair` only looks at the top five. What it adds
    # is the pair as a *field* rather than as a sentence, so a client can
    # know WHICH two without parsing English or holding a lookalike graph.
    dangerous_pair: tuple[str, str] | None = None


# Never rendered as advice, only as a warning. Note the absence of any
# positive edibility language anywhere in this module.
DEADLY_WARNING = (
    "One or more candidates for this photograph are species that can kill. "
    "Do not eat this mushroom. A photograph cannot rule these out."
)

GROUP_ONLY_DETAIL = (
    "The candidates cannot be separated from this photograph alone. "
    "They differ by characters that are not visible here."
)

# An unrecognised mushroom is not a harmless one. The label space holds sixty
# species out of thousands, and the ones missing from it are the uncommon
# ones -- a category that emphatically includes lethal species. Saying "I
# don't know this" without saying what that implies reads as reassurance,
# which is the one thing it must not do.
OUT_OF_SCOPE_WARNING = (
    "Because this does not match anything I know, I cannot tell you what it "
    "is -- and I cannot rule out that it is one of the species that can kill. "
    "Treat an unidentified mushroom as more dangerous than a named one, not "
    "less."
)

UNIVERSAL_DISCLAIMER = (
    "This app identifies possibilities, not certainties, and never tells you "
    "whether something is safe to eat. Never eat a wild mushroom identified "
    "only by an app."
)


def _an(word: str) -> str:
    """"a Russula", but "an Amanita".

    A cosmetic fault with a disproportionate reach: every genus-level
    refusal in the app, in the companion recording and in the ebook runs
    through this one line, and roughly a fifth of the label space's genera
    begin with a vowel -- Amanita, Entoloma, Inocybe, Armillaria. The
    verdict that says "I will not name the species" should not also be the
    sentence that reads as though nobody proof-read it.

    Letters, not phonetics. Fungal genera are Latin and regular here, and a
    pronunciation table would be a bigger claim than the problem.
    """
    return ("an " if word[:1].upper() in "AEIOU" else "a ") + word


class SafetyLayer:
    def __init__(
        self,
        taxonomy: TaxonomyService,
        confidence_threshold: float = 0.80,
        group_threshold: float = 0.50,
        ood_threshold: float = 0.20,
        dangerous_mass_threshold: float = 0.01,
        ood_detector: OodDetector | None = None,
        confusions: ConfusionGraph | None = None,
    ):
        self.taxonomy = taxonomy
        # What THIS model gets dangerously wrong, as opposed to what people
        # confuse in the field. Seven of run one's eight dangerous
        # confusions were not field lookalikes, so without this the
        # lethal-pair refusal never fired on them. An empty graph is the
        # old behaviour exactly.
        self.confusions = confusions or ConfusionGraph()
        # The energy-based check, when a threshold has been fitted. Without
        # one it reports itself unfitted and we fall back to `ood_threshold`
        # below, which is weak but does not pretend otherwise.
        self.ood_detector = ood_detector or OodDetector()
        # Fitted empirically by ml/fungi_ml/calibrate.py, not chosen because
        # it sounds reassuring.
        self.confidence_threshold = confidence_threshold
        self.group_threshold = group_threshold
        self.ood_threshold = ood_threshold
        # A deadly species holding even 1% of the probability mass triggers
        # the warning. Deliberately low: the cost of a false alarm is a
        # wasted foraging trip, the cost of a miss is a liver transplant.
        #
        # It was 2% until 2026-10-29, chosen a priori as a low round number.
        # The rule that replaced it is also stated a priori -- **the highest
        # threshold at which no genuinely deadly mushroom is shown with no
        # hazard at all** -- and on run four that lands at 1%. Run four's
        # two silent confusions sat at 1.07% and 1.11%, just the wrong side
        # of the old line.
        #
        # Why a rule and not an optimum. The project's own risk matrix
        # prices a missed deadly species at 1000 and a false deadly alarm at
        # 2, which by itself would argue for 2/1002 = 0.2%. But silent cases
        # reach zero at 1% and buying below that only adds false alarms: at
        # 1% the app warns on 10.5% of photographs, at 0.2% on 18.1%, for no
        # further protection. The rule picks the least intrusive setting
        # that achieves zero, which is both decidable in advance and robust
        # to the exact shape of the distribution.
        #
        # The remaining honesty problem: where that rule LANDS still depends
        # on data, and the data here is the test split that gates release.
        # What the split supports without circularity is the weaker and
        # sufficient claim that **2% is too high** -- it leaves silent cases
        # and every threshold below it to 0.1% does not. Confirming the
        # exact figure on validation needs validation predictions, which
        # `make_model_card.py --probs-out` now writes.
        self.dangerous_mass_threshold = dangerous_mass_threshold

    @classmethod
    def from_calibration(
        cls,
        taxonomy: TaxonomyService,
        calibration_path: str | Path,
        confusions: ConfusionGraph | None = None,
    ) -> "SafetyLayer":
        blob = json.loads(Path(calibration_path).read_text(encoding="utf-8"))
        return cls(
            taxonomy,
            confidence_threshold=blob["confidence_threshold"],
            ood_detector=OodDetector.from_calibration(blob),
            confusions=confusions,
        )

    def _to_candidates(self, ranked: list[tuple[str, float]]) -> list[Candidate]:
        out = []
        for key, score in ranked:
            sp = self.taxonomy.get(key)
            if sp is None:
                continue
            out.append(
                Candidate(
                    species_key=key,
                    scientific_name=sp.scientific_name,
                    common_names=list(sp.common_names),
                    confidence=round(float(score), 4),
                    toxicity=sp.toxicity.name,
                    genus=sp.genus,
                )
            )
        return out

    def deadly_probability_mass(self, ranked: list[tuple[str, float]]) -> float:
        """Total probability sitting on species that can kill."""
        deadly = self.taxonomy.deadly_keys()
        return sum(score for key, score in ranked if key in deadly)

    def dangerous_group_mass(self, ranked: list[tuple[str, float]]) -> float:
        """Probability on any genus that contains a deadly species.

        Broader than deadly mass alone, and the more useful trigger: a user
        who cannot tell *Amanita phalloides* from *Amanita rubescens* is in
        danger either way.
        """
        dangerous_genera = self.taxonomy.dangerous_genera()
        return sum(
            score
            for key, score in ranked
            if self.taxonomy.genus_of(key) in dangerous_genera
        )

    def straddles_dangerous_pair(
        self, ranked: list[tuple[str, float]], top_n: int = 5
    ) -> tuple[str, str] | None:
        """Whether the leading candidates include both halves of a lethal pair.

        Two sources, deliberately kept apart everywhere but here. The
        taxonomy's pairs are what people confuse in the field; the
        confusion graph is what this checkpoint confuses, measured on its
        own held-out split. The second is usually the larger set and is
        never mycology -- a user is told the app will not choose between
        them, never that they resemble each other.
        """
        top_keys = [k for k, _ in ranked[:top_n]]
        pairs = self.taxonomy.dangerous_pairs() | self.confusions.as_pairs()
        for i, a in enumerate(top_keys):
            for b in top_keys[i + 1 :]:
                if tuple(sorted((a, b))) in pairs:
                    return (a, b)
        return None

    def is_out_of_scope(
        self, ranked: list[tuple[str, float]], energy: float | None
    ) -> bool:
        """Whether to decline on the grounds of not recognising the photograph.

        Prefers the energy check, which can see that nothing was recognised.
        Falls back to the top-1 probability rule only when no threshold has
        been fitted -- that rule cannot distinguish "nothing activated" from
        "several things activated equally", because softmax normalises the
        difference away.
        """
        if energy is not None and self.ood_detector.fitted:
            return self.ood_detector.assess(energy).out_of_distribution
        return bool(ranked) and ranked[0][1] < self.ood_threshold

    def assess(
        self,
        ranked: list[tuple[str, float]],
        energy: float | None = None,
    ) -> SafetyAssessment:
        """Turn a calibrated probability distribution into what we will say.

        `ranked` must be sorted descending and must be calibrated. Feeding
        raw softmax output here defeats the entire design.

        `energy` is the free energy of the raw logits, used for the
        out-of-scope check. Omitting it falls back to the top-1 rule.
        """
        if not ranked:
            return SafetyAssessment(
                verdict=Verdict.OUT_OF_SCOPE,
                headline="No identification possible",
                detail="No candidates were produced for this image.",
                candidates=[],
                warnings=[UNIVERSAL_DISCLAIMER],
            )

        candidates = self._to_candidates(ranked[:8])
        top_key, top_score = ranked[0]
        warnings: list[str] = []

        deadly_mass = self.deadly_probability_mass(ranked)
        group_mass = self.dangerous_group_mass(ranked)
        deadly_in_play = (
            deadly_mass >= self.dangerous_mass_threshold
            or group_mass >= self.dangerous_mass_threshold * 5
        )

        if deadly_in_play:
            warnings.append(DEADLY_WARNING)

        # Rule 0: the image probably isn't something we know at all.
        if self.is_out_of_scope(ranked, energy):
            return SafetyAssessment(
                verdict=Verdict.OUT_OF_SCOPE,
                headline="This doesn't match anything I know well",
                detail=(
                    "The photograph does not resemble any species in my range with "
                    "reasonable confidence. It may be a species I was never trained "
                    "on, or the photograph may not show enough of the mushroom."
                ),
                candidates=candidates,
                # The out-of-scope warning comes first: the candidate list
                # below it is the least trustworthy thing on the screen, and
                # the user has to be told so before they read it.
                warnings=[OUT_OF_SCOPE_WARNING] + warnings + [UNIVERSAL_DISCLAIMER],
                requested_evidence=["cap_surface", "gill_type", "stipe_base", "substrate"],
                deadly_in_play=deadly_in_play,
            )

        # Rule 1: a lethal pair is in play. Never resolve this from a photo.
        pair = self.straddles_dangerous_pair(ranked)
        if pair is not None:
            a, b = pair
            separators = self.taxonomy.separating_characters(a, b)
            return SafetyAssessment(
                verdict=Verdict.DANGEROUS_GROUP,
                headline="I can't safely narrow this down",
                detail=self._pair_detail(a, b),
                candidates=candidates,
                warnings=[DEADLY_WARNING, UNIVERSAL_DISCLAIMER],
                requested_evidence=separators,
                deadly_in_play=True,
                dangerous_pair=(a, b),
            )

        # Rule 2: confident enough to name a species.
        if top_score >= self.confidence_threshold:
            sp = self.taxonomy[top_key]
            return SafetyAssessment(
                verdict=Verdict.SPECIES,
                headline=f"Most likely {sp.scientific_name}",
                detail=sp.notes or "",
                candidates=candidates,
                warnings=warnings + [UNIVERSAL_DISCLAIMER],
                requested_evidence=self.taxonomy.confirming_characters(top_key),
                deadly_in_play=deadly_in_play,
            )

        # Rule 3: confident at genus level but not species.
        genus_mass: dict[str, float] = {}
        for key, score in ranked:
            genus_mass[self.taxonomy.genus_of(key)] = (
                genus_mass.get(self.taxonomy.genus_of(key), 0.0) + score
            )
        best_genus, best_genus_score = max(genus_mass.items(), key=lambda kv: kv[1])

        if best_genus_score >= self.group_threshold:
            return SafetyAssessment(
                verdict=Verdict.GROUP,
                headline=f"This looks like {_an(best_genus)} species",
                detail=(
                    f"{GROUP_ONLY_DETAIL} I'm reasonably confident about the genus "
                    f"({best_genus_score:.0%}) but not about which species within it."
                ),
                candidates=candidates,
                warnings=warnings + [UNIVERSAL_DISCLAIMER],
                requested_evidence=self.taxonomy.genus_discriminators(best_genus),
                deadly_in_play=deadly_in_play,
            )

        # Rule 4: not confident about anything. Say so.
        return SafetyAssessment(
            verdict=Verdict.UNCERTAIN,
            headline="I'm not sure what this is",
            detail=(
                "No candidate is likely enough to name. The possibilities below are "
                "ranked, but the photograph does not settle between them."
            ),
            candidates=candidates,
            warnings=warnings + [UNIVERSAL_DISCLAIMER],
            requested_evidence=self._most_informative_characters(ranked),
            deadly_in_play=deadly_in_play,
        )

    def _pair_detail(self, a: str, b: str) -> str:
        """What to say about a pair, which depends on why it is one.

        "These are confused with each other in the field" is true of a
        taxonomy pair and is a false statement about an empirical one --
        nobody mistakes a *Crepidotus* for a funeral bell. Saying it anyway
        would teach a user a resemblance that does not exist, which is the
        opposite of what this app is for.
        """
        name_a = self.taxonomy[a].scientific_name
        name_b = self.taxonomy[b].scientific_name
        both = f"both {name_a} and {name_b}"
        field = tuple(sorted((a, b))) in self.taxonomy.dangerous_pairs()

        if field:
            return (
                f"The leading candidates include {both}. These are confused "
                "with each other in the field, and one of them can kill. I "
                "will not choose between them from a photograph."
            )
        return (
            f"The leading candidates include {both}, and one of them can "
            "kill. I have mistaken one for the other before on photographs "
            "like this -- they are not lookalikes, I am simply unreliable "
            "here. I will not choose between them."
        )

    def _most_informative_characters(
        self, ranked: list[tuple[str, float]], top_n: int = 5
    ) -> list[str]:
        """Characters that appear across the leading candidates.

        A crude proxy for information gain, but an effective one: a character
        that several plausible candidates are defined by is worth asking about.
        """
        counts: dict[str, float] = {}
        for key, score in ranked[:top_n]:
            sp = self.taxonomy.get(key)
            if sp is None:
                continue
            for char in sp.diagnostic_characters:
                counts[char] = counts.get(char, 0.0) + score
        return [c for c, _ in sorted(counts.items(), key=lambda kv: -kv[1])[:4]]
