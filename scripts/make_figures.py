#!/usr/bin/env python3
"""Create analysis plots from normalized CSV; requires matplotlib and pandas."""
import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv", type=Path)
    p.add_argument("--out-dir", type=Path, default=Path("results/figures"))
    args = p.parse_args()
    df = pd.read_csv(args.csv)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    if {"trace", "prefetcher", "speedup"}.issubset(df.columns):
        ax = df.pivot(index="trace", columns="prefetcher", values="speedup").plot.bar(figsize=(12, 5))
        ax.set_ylabel("IPC speed-up vs baseline")
        ax.set_title(f"Per-trace speed-up (n={df.trace.nunique()} traces)")
        plt.tight_layout(); plt.savefig(args.out_dir / "speedup_by_trace.png", dpi=180); plt.close()
    if {"accuracy", "coverage", "prefetcher"}.issubset(df.columns):
        fig, ax = plt.subplots(figsize=(6, 5))
        for name, group in df.groupby("prefetcher"):
            ax.scatter(group.accuracy, group.coverage, label=name)
        ax.set(xlabel="Accuracy", ylabel="Coverage", title=f"Accuracy vs coverage (n={len(df)} runs)")
        ax.legend(); fig.tight_layout(); fig.savefig(args.out_dir / "accuracy_coverage.png", dpi=180); plt.close(fig)
    if {"trace", "prefetcher", "baseline_l1i_mpki", "l1i_mpki"}.issubset(df.columns):
        plot = df.groupby("prefetcher")[["baseline_l1i_mpki", "l1i_mpki"]].mean().plot.bar(figsize=(8, 5))
        plot.set_ylabel("L1I MPKI"); plot.set_title(f"L1I MPKI before and after (n={df.trace.nunique()} traces)")
        plt.tight_layout(); plt.savefig(args.out_dir / "l1i_mpki_before_after.png", dpi=180); plt.close()
    if {"prefetcher", "storage_bytes", "geomean_speedup"}.issubset(df.columns):
        fig, ax = plt.subplots(figsize=(7, 5))
        for name, group in df.groupby("prefetcher"):
            ax.scatter(group.storage_bytes, group.geomean_speedup, label=name)
        ax.set(xlabel="Added storage (bytes)", ylabel="Geometric mean speed-up", title="Storage vs speed-up")
        ax.legend(); fig.tight_layout(); fig.savefig(args.out_dir / "storage_speedup.png", dpi=180); plt.close(fig)


if __name__ == "__main__":
    main()
