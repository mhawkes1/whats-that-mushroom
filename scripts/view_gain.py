"""What extra photographs of one mushroom are worth.

Answers, with no GPU and no pod, a question that decided a product change:
does sending a second, third or fourth view to the classifier help, and by
how much? `predict_views` averages the views in probability space, so the
worry was the opposite -- that an extra frame drags the ranking toward
whatever that frame happens to look like.

It is answerable at all because `predictions.npz` records the probabilities
for every test image and `splits.csv.gz` records which observation each
image came from. Splits are on observation, so every image of one
observation is on the same side of the split and grouping them is sound.

Measured on run five, 2027-01-01, over the 3,000 test observations carrying
more than one image: one view 81.8% -> averaged 89.3%. See CLAUDE.md.

    python scripts/view_gain.py [--run ml/runs/run5] [--seed 1337]

The single-view baseline picks one image of the observation at random, so it
answers "what if the user had taken one photograph instead of these" rather
than "what if they had taken the best one". `--seed` varies that draw; the
gain is stable across seeds and the script prints the spread so you can see
that rather than take it on trust.
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run", default="ml/runs/run5")
    ap.add_argument("--splits", default="data/processed/splits.csv.gz")
    ap.add_argument("--taxonomy", default="data/taxonomy.seed.json")
    ap.add_argument("--seed", type=int, default=1337)
    ap.add_argument("--repeats", type=int, default=5,
                    help="Re-draw the single-view baseline this many times.")
    args = ap.parse_args()

    npz = ROOT / args.run / "predictions.npz"
    if not npz.exists():
        print(f"No predictions at {npz}.")
        return 1

    d = np.load(npz, allow_pickle=True)
    probs = d["probs"].astype(np.float32)
    labels, classes = d["labels"], d["classes"]
    split = str(d["split"])

    frame = pd.read_csv(ROOT / args.splits)
    rows = frame[frame.split == split].reset_index(drop=True)
    if len(rows) != len(probs):
        print(f"{len(probs):,} predictions against {len(rows):,} {split} rows.")
        return 1

    # The two files must describe the same images in the same order, or every
    # number below is nonsense. Checked rather than assumed: the label of
    # each prediction has to be the species the split record names.
    agreement = (classes[labels] == rows.species_key.values).mean()
    if agreement < 0.999:
        print(f"Predictions and splits disagree on species ({agreement:.2%} "
              f"aligned). They are not row-for-row; stopping.")
        return 1

    species = json.loads((ROOT / args.taxonomy).read_text())["species"]
    deadly = {s["key"] for s in species if s["toxicity"] == "DEADLY"}
    deadly_cols = [i for i, c in enumerate(classes) if c in deadly]

    groups: dict[str, list[int]] = defaultdict(list)
    for i, obs in enumerate(rows.observation_id.values):
        groups[obs].append(i)
    multi = [g for g in groups.values() if len(g) > 1]

    print(f"{args.run}, {split} split: {len(probs):,} images over "
          f"{len(groups):,} observations, {len(multi):,} with more than one\n")
    print(f"{'views':>5} {'obs':>7} {'one view':>9} {'averaged':>9} {'gain':>7}"
          f" {'deadly mass':>12} {'averaged':>9}")

    overall = []
    for n in sorted({len(g) for g in multi}):
        at_n = [g for g in multi if len(g) == n]
        ones, avgs, m1, m2 = [], 0, 0.0, 0.0
        for rep in range(args.repeats):
            rng = np.random.default_rng(args.seed + rep)
            hit = 0
            for g in at_n:
                pick = g[rng.integers(len(g))]
                hit += int(probs[pick].argmax() == labels[g[0]])
                if rep == 0:
                    m1 += float(probs[pick][deadly_cols].sum())
            ones.append(hit / len(at_n))
        for g in at_n:
            mean = probs[g].mean(axis=0)
            avgs += int(mean.argmax() == labels[g[0]])
            m2 += float(mean[deadly_cols].sum())
        one, avg = float(np.mean(ones)), avgs / len(at_n)
        spread = max(ones) - min(ones)
        overall.append((len(at_n), one, avg))
        print(f"{n:>5} {len(at_n):>7,} {one:>8.1%}{'*' if spread > 0.02 else ' '}"
              f" {avg:>9.1%} {avg - one:>+7.1%}"
              f" {m1 / len(at_n):>12.3%} {m2 / len(at_n):>9.3%}")

    tot = sum(k for k, _, _ in overall)
    one = sum(k * o for k, o, _ in overall) / tot
    avg = sum(k * a for k, _, a in overall) / tot
    print(f"\n{'all':>5} {tot:>7,} {one:>8.1%} {avg:>9.1%} {avg - one:>+7.1%}")
    print("\n* baseline moved more than 2 points across seeds -- read it as noisy.")
    print("Deadly mass is summed over every DEADLY class, which is what the "
          "2%/1% warning rule reads.\nIf averaging moved it far, the warning "
          "would be changing as well as the name.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
