# Baseline report (Phase 3)

Generated: 2026-12-09 by `scripts/baseline_report.py` (never by hand).

## Setup

- Binary: `bin/1C.fullBW.baseline` (ChampSim pinned commit in `docs/env.md`).
- Config: `dpc4/1C.fullBW.baseline.json`, sha256 `e880ee7f34cc7582aa168c5b86cc1df83d45ba8cba93116575ada50948630472`.
- Window: 10,000,000 warm-up + 50,000,000 simulation instructions.
- Command: `bin/1C.fullBW.baseline --warmup-instructions 10000000 --simulation-instructions 50000000 <trace>`.
- Outputs: `results/raw/baseline/<trace>/`.

## Survey / baseline results

- Traces run: 6 (of the 6 pilot candidates).
- L1I MPKI: min 4.14, median 5.99, max 15.36.
- IPC: min 0.425, median 0.814, max 1.096.
- Figure: PENDING - matplotlib not installed on the generating machine; rerun scripts/baseline_report.py where it is.

## Determinism

- Single machine: run one trace twice, `scripts/check_determinism.py` on two output dirs. Status: PENDING.
- Cross-machine (two laptops, same toolchain): same check before mixing results. Status: PENDING.

## DPC-4 eval.xlsx comparison (best effort, 30 min cap)

- Status: PENDING — compare per-trace baseline IPC with `DPC4/scripts/eval.xlsx`; if absent, record "no published per-trace reference located for these traces".

## Threats / caveats

- Survey window may differ from the official DPC-4 window (open decision D2).
- Baseline IPC depends on the pinned commit only; do not compare against other ChampSim versions.
