#!/usr/bin/env python3
"""Geometric mean speed-up and deterministic percentile bootstrap intervals."""
import argparse
import csv
import itertools
import math
from pathlib import Path

try:
    import numpy as np
except ImportError:  # Keep the preregistered analysis runnable on a stdlib-only host.
    np = None


def gmean(values):
    x = [float(value) for value in values]
    if not x or any(not math.isfinite(value) or value <= 0 for value in x):
        raise ValueError("geometric mean requires finite, positive observations")
    return math.exp(sum(math.log(value) for value in x) / len(x))


def boot_ci(values, n_boot=10_000, seed=20261210):
    x = [float(value) for value in values]
    if not x:
        raise ValueError("cannot bootstrap an empty sample")
    if np is not None:
        rng = np.random.default_rng(seed)
        estimates = [gmean([x[i] for i in rng.integers(0, len(x), len(x))]) for _ in range(n_boot)]
    elif len(x) <= 6:
        # Exact nonparametric bootstrap distribution; for the six-trace pilot
        # this is only 6^6 = 46,656 samples and avoids a third-party dependency.
        estimates = [gmean(sample) for sample in itertools.product(x, repeat=len(x))]
    else:
        import random
        rng = random.Random(seed)
        estimates = [gmean([rng.choice(x) for _ in x]) for _ in range(n_boot)]
    estimates.sort()

    def percentile(q):
        position = (len(estimates) - 1) * q
        lower = math.floor(position)
        upper = math.ceil(position)
        fraction = position - lower
        return estimates[lower] * (1 - fraction) + estimates[upper] * fraction

    low = percentile(0.025)
    high = percentile(0.975)
    return gmean(x), low, high


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="CSV with prefetcher, split, speedup")
    parser.add_argument("--output", type=Path, default=Path("results/csv/geomean_ci.csv"))
    args = parser.parse_args()
    groups = {}
    with args.input.open(newline="") as f:
        for row in csv.DictReader(f):
            groups.setdefault((row["prefetcher"], row["split"]), []).append(float(row["speedup"]))
    split_groups = dict(groups)
    for name in {key[0] for key in split_groups}:
        groups[(name, "all")] = [value for (prefetcher, _), values in split_groups.items()
                                   if prefetcher == name for value in values]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["prefetcher", "split", "n", "geomean_speedup", "ci95_low", "ci95_high"])
        for (name, split), values in sorted(groups.items()):
            mean, low, high = boot_ci(values)
            writer.writerow([name, split, len(values), mean, low, high])


if __name__ == "__main__":
    main()
