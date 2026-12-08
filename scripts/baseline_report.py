#!/usr/bin/env python3
"""Phase 3: baseline evidence (Tejesh C, Teammate B).

Generates docs/baseline_report.md and results/figures/fig_baseline_mpki_ipc.png
from the survey CSV, the trace selection and the pinned baseline config.
Also performs the best-effort DPC-4 eval.xlsx comparison note.

Usage:
  python3 scripts/baseline_report.py [--survey results/csv/survey.csv]
                                      [--selected traces/selected.csv]
                                      [--config extern/ChampSim/dpc4/1C.fullBW.baseline.json]
"""
import argparse
import csv
import hashlib
from datetime import date
from pathlib import Path
from statistics import median

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    HAVE_MPL = True
except ImportError:  # report still generated; figure flagged as pending
    HAVE_MPL = False


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--survey", type=Path, default=Path("results/csv/survey.csv"))
    p.add_argument("--selected", type=Path, default=Path("traces/selected.csv"))
    p.add_argument("--candidates", type=Path, default=Path("traces/candidates.txt"))
    p.add_argument("--config", type=Path,
                   default=Path("extern/ChampSim/dpc4/1C.fullBW.baseline.json"))
    p.add_argument("--report", type=Path, default=Path("docs/baseline_report.md"))
    p.add_argument("--figure", type=Path,
                   default=Path("results/figures/fig_baseline_mpki_ipc.png"))
    args = p.parse_args()

    with args.survey.open(newline="") as f:
        survey = [r for r in csv.DictReader(f)
                  if r.get("prefetcher", "baseline").lower() == "baseline"]
    split, stratum = {}, {}
    if args.selected.exists():
        with args.selected.open(newline="") as f:
            for r in csv.DictReader(f):
                split[r["name"]] = r["split"]
                stratum[r["name"]] = r["stratum"]
    for r in survey:
        r["split"] = split.get(r["trace"], "survey")
        r["stratum"] = stratum.get(r["trace"], "0")

    # ---- figure: per-trace baseline IPC and L1I MPKI, coloured by stratum ----
    figure_note = (f"results/figures/fig_baseline_mpki_ipc.png (n={len(survey)})")
    if HAVE_MPL:
        survey.sort(key=lambda r: float(r["l1i_mpki"]))
        names = [r["trace"] for r in survey]
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8), sharex=True)
        colors = {s: c for s, c in zip("01234", ["#999", "#1f77b4", "#2ca02c",
                                                 "#ff7f0e", "#d62728"])}
        for ax, val, lab in ((ax1, "ipc", "IPC"), (ax2, "l1i_mpki", "L1I MPKI")):
            ax.bar(range(len(survey)), [float(x[val]) for x in survey],
                   color=[colors.get(x["stratum"], "#999") for x in survey])
            ax.set_ylabel(lab)
        ax2.set_xticks(range(len(names)))
        ax2.set_xticklabels(names, rotation=90, fontsize=6)
        ax1.set_title(f"Baseline (no L1I prefetcher): IPC and L1I MPKI "
                      f"(n={len(survey)} survey traces, 10M warm-up / 50M sim)")
        args.figure.parent.mkdir(parents=True, exist_ok=True)
        fig.tight_layout()
        fig.savefig(args.figure, dpi=180)
        plt.close(fig)
    else:
        figure_note = ("PENDING - matplotlib not installed on the generating"
                       " machine; rerun scripts/baseline_report.py where it is")

    # ---- report ----
    cfg_hash = (hashlib.sha256(args.config.read_bytes()).hexdigest()
                if args.config.exists() else "BLOCKED: config not checked out")
    mpki = [float(r["l1i_mpki"]) for r in survey]
    ipc = [float(r["ipc"]) for r in survey]
    candidate_count = sum(
        1 for line in args.candidates.read_text(encoding="utf-8").splitlines()
        if line.strip()) if args.candidates.exists() else len(survey)
    lines = [
        "# Baseline report (Phase 3)",
        "",
        f"Generated: {date.today()} by `scripts/baseline_report.py` (never by hand).",
        "",
        "## Setup",
        "",
        "- Binary: `bin/1C.fullBW.baseline` (ChampSim pinned commit in `docs/env.md`).",
        f"- Config: `dpc4/1C.fullBW.baseline.json`, sha256 `{cfg_hash}`.",
        "- Window: 10,000,000 warm-up + 50,000,000 simulation instructions.",
        "- Command: `bin/1C.fullBW.baseline --warmup-instructions 10000000"
        " --simulation-instructions 50000000 <trace>`.",
        "- Outputs: `results/raw/baseline/<trace>/`.",
        "",
        "## Survey / baseline results",
        "",
        f"- Traces run: {len(survey)} (of the {candidate_count} pilot candidates).",
        f"- L1I MPKI: min {min(mpki):.2f}, median {median(mpki):.2f},"
        f" max {max(mpki):.2f}.",
        f"- IPC: min {min(ipc):.3f}, median {median(ipc):.3f},"
        f" max {max(ipc):.3f}.",
        f"- Figure: {figure_note}.",
        "",
        "## Determinism",
        "",
        "- Single machine: run one trace twice, `scripts/check_determinism.py`"
        " on two output dirs. Status: PENDING.",
        "- Cross-machine (two laptops, same toolchain): same check before mixing"
        " results. Status: PENDING.",
        "",
        "## DPC-4 eval.xlsx comparison (best effort, 30 min cap)",
        "",
        "- Status: PENDING — compare per-trace baseline IPC with"
        " `DPC4/scripts/eval.xlsx`; if absent, record"
        " \"no published per-trace reference located for these traces\".",
        "",
        "## Threats / caveats",
        "",
        "- Survey window may differ from the official DPC-4 window (open decision D2).",
        "- Baseline IPC depends on the pinned commit only; do not compare against"
        " other ChampSim versions.",
    ]
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    if figure_note.startswith("PENDING"):
        print(figure_note)
    print(f"wrote {args.report} (n={len(survey)})")


if __name__ == "__main__":
    main()
