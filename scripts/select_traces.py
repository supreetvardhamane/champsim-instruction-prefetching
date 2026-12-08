#!/usr/bin/env python3
"""Phase 2 step 4: stratify the survey results and select the final 20 traces.

Inputs : results/csv/survey.csv  (trace,l1i_mpki columns; from parse_stats.py
         over results/raw/baseline), traces/candidates.txt
Rule   : sort by L1I MPKI, 4 quartile strata, random.seed(20261209),
         5 traces per stratum, ~half train / half held-out per stratum
         (10/10 overall). Selection uses only baseline numbers.
Outputs: traces/selected.csv (name,path,mpki,stratum,split) and
         traces/urls_selected.txt (download URLs for the 20).

Usage: python3 scripts/select_traces.py [--survey results/csv/survey.csv]
"""
import argparse
import csv
import random
from pathlib import Path

SEED = 20261209          # fixed in docs/prereg.md
PER_STRATUM = 5
STRATA = 4
BASE = "https://traces.rbera.com/dpc4/"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--survey", type=Path, default=Path("results/csv/survey.csv"))
    p.add_argument("--candidates", type=Path, default=Path("traces/candidates.txt"))
    p.add_argument("--selected", type=Path, default=Path("traces/selected.csv"))
    p.add_argument("--urls", type=Path, default=Path("traces/urls_selected.txt"))
    args = p.parse_args()

    with args.survey.open(newline="") as f:
        rows = [r for r in csv.DictReader(f)
                if r.get("prefetcher", "baseline").lower() == "baseline"]
    if len(rows) < STRATA * PER_STRATUM:
        raise SystemExit(f"survey has {len(rows)} baseline rows; need {STRATA*PER_STRATUM}")
    candidates = set(args.candidates.read_text().split())
    # parse_stats names a trace by its results directory; we standardize on
    # the trace file's basename without the .champsim.gz suffix
    # (e.g. gtrace_v2/arizona/arizona_0005.champsim.gz -> arizona_0005).
    stem_to_path = {}
    for c in candidates:
        name = Path(c).name
        if name.endswith(".champsim.gz"):
            name = name[: -len(".champsim.gz")]
        stem_to_path[name] = c
    rows = [r for r in rows if r["trace"] in stem_to_path]
    # trace name -> manifest path
    path_of = stem_to_path
    rows.sort(key=lambda r: float(r["l1i_mpki"]))

    # contiguous quartile strata of the MPKI-sorted list (low -> high)
    n = len(rows)
    bounds = [round(i * n / STRATA) for i in range(STRATA + 1)]
    strata = [rows[bounds[i]:bounds[i + 1]] for i in range(STRATA)]
    rng = random.Random(SEED)
    picked = []
    for si, stratum in enumerate(strata, 1):
        chosen = rng.sample(stratum, PER_STRATUM)
        # 5 per stratum: alternate 3/2 train counts so the overall split is 10/10
        n_train = 3 if si % 2 == 1 else 2
        train = {r["trace"] for r in rng.sample(chosen, n_train)}
        for r in chosen:
            r = dict(r, stratum=si, path=path_of[r["trace"]],
                     split="train" if r["trace"] in train else "heldout")
            picked.append(r)

    picked.sort(key=lambda r: float(r["l1i_mpki"]))
    args.selected.parent.mkdir(parents=True, exist_ok=True)
    with args.selected.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["name", "path", "mpki", "stratum", "split"])
        w.writeheader()
        for r in picked:
            w.writerow({"name": r["trace"], "path": r["path"],
                        "mpki": f"{float(r['l1i_mpki']):.4f}",
                        "stratum": r["stratum"], "split": r["split"]})

    args.urls.write_text(
        "\n".join(BASE + r["path"] for r in picked) + "\n", encoding="utf-8")

    n_train = sum(1 for r in picked if r["split"] == "train")
    print(f"selected {len(picked)} traces ({n_train} train, {len(picked)-n_train} held-out)")
    print(f"wrote {args.selected} and {args.urls}")


if __name__ == "__main__":
    main()
