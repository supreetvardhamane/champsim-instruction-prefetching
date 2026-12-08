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
# 12 GiB download budget (prereg cut, 8 Dec 2026): the candidate pool is the
# 6 smallest of the seeded 40, so the design shrinks to 2 strata x 3 traces,
# split 3 train / 3 held-out.
STRATA = 2
PER_STRATUM = 3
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
    candidates = set(args.candidates.read_text().split())
    strata_count = max(1, min(STRATA, len([r for r in rows]) // PER_STRATUM))
    if len(rows) < strata_count * PER_STRATUM:
        raise SystemExit(f"survey has {len(rows)} baseline rows; need {strata_count*PER_STRATUM}")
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

    # contiguous strata of the MPKI-sorted list (low -> high); at most 2x3 here
    n = len(rows)
    strata_count = max(1, min(STRATA, n // PER_STRATUM))
    bounds = [round(i * n / strata_count) for i in range(strata_count + 1)]
    strata = [rows[bounds[i]:bounds[i + 1]] for i in range(strata_count)]
    rng = random.Random(SEED)
    picked = []
    for si, stratum in enumerate(strata, 1):
        chosen = rng.sample(stratum, PER_STRATUM)
        # 3 per stratum: 2/1 train counts so the overall split is 3/3
        n_train = 2 if si % 2 == 1 else 1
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
