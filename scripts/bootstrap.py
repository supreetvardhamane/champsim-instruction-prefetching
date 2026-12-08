#!/usr/bin/env python3
"""Geometric mean speed-up and deterministic percentile bootstrap intervals."""
import argparse
import csv
import math
from pathlib import Path

import numpy as np


def gmean(values):
    x = np.asarray(values, dtype=float)
    if x.size == 0 or np.any(~np.isfinite(x)) or np.any(x <= 0):
        raise ValueError("geometric mean requires finite, positive observations")
    return float(np.exp(np.mean(np.log(x))))


def boot_ci(values, n_boot=10_000, seed=20261210):
    x = np.asarray(values, dtype=float)
    if x.size == 0:
        raise ValueError("cannot bootstrap an empty sample")
    rng = np.random.default_rng(seed)
    estimates = np.array([gmean(x[rng.integers(0, x.size, x.size)]) for _ in range(n_boot)])
    return gmean(x), float(np.percentile(estimates, 2.5)), float(np.percentile(estimates, 97.5))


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
