# Pre-registration (commit this before any tuning)

This file is committed before any prefetcher result is looked at (plan section
2, step 4). The prereg commit hash is recorded below after committing.

## Pins

- ChampSim commit: `6513c5c45212ca677a9f046a51f278a70b0360f0` (verified from the
  remote; re-verify with `git -C extern/ChampSim rev-parse HEAD` at build time).
- Baseline config: `extern/ChampSim/dpc4/1C.fullBW.baseline.json`
  (sha256 recorded in `docs/env.md` after checkout). Baseline stays unchanged
  except the `L1I.prefetcher` field; verified by `scripts/check_config_diff.py`.

## Trace selection (fixed before any prefetcher result)

- Population: all 359 `gtrace_v2` traces in `https://traces.rbera.com/dpc4/manifest.txt`.
- Candidate pool: `random.seed(20261208)`, `random.sample` of 40 distinct
  traces (`traces/candidates.txt`, `traces/urls_candidates.txt`), no IPC looked at.
- Survey: baseline runs on all 40 candidates; these runs double as the
  baseline results for the selected traces.
- Selection: sort the 40 by baseline L1I MPKI; 4 quartile strata;
  `random.seed(20261209)` pick 5 per stratum = 20 traces; within each stratum
  split ~half train / half held-out (10/10 overall) → `traces/selected.csv`.
  Selection never uses prefetcher results.

## Study window

- Warm-up 10,000,000 instructions, simulation 50,000,000 instructions
  (default; confirm flag spellings with the binary's `--help`, record in
  `docs/env.md`). The official DPC-4 window was not located in the DPC4
  scripts at plan-writing time — declared as a limitation if kept.

## Metrics

- speed-up = IPC(prefetcher) / IPC(baseline), per trace.
- L1I MPKI = 1000 × L1I demand misses / retired instructions.
- accuracy = useful / issued L1I prefetches (`pf_useful` / `pf_issued`;
  if a counter is missing, count inside the module and print in
  `prefetcher_final_stats`; never patch the core).
- coverage = (baseline L1I misses − misses with prefetcher) / baseline L1I misses.

## Tuning grid (training traces only)

- next-line: degree d ∈ {1, 2, 4} (variants `l1i_nextline_d{1,2,4}`).
- FDIP-style: lookahead L ∈ {2, 4} × queue depth ∈ {16, 32} (≤ 4 variants).
- EIP-style: table 64 vs 128 sets × 4 ways × 1–2 confidence settings.
- Cut ladder (if machine time runs short, in this order, recorded here first):
  1. drop the grid to ≤ 5 variants total;
  2. reduce to 16 traces (4/stratum, 8/8);
  3. shorten the window to 5 M / 25 M (faculty confirmation);
  4. never: remove traces after seeing results, skip the held-out run or the CIs.

## Freeze

One best variant per family chosen by training geomean speed-up; frozen
parameters written here and committed before held-out runs. Freeze commit
hash: `PENDING`.

## Statistics

Geometric-mean speed-up with 95 % bootstrap CI (10,000 resamples,
`numpy.random.default_rng(20261210)`), reported for train, held-out and all,
with n. A gain is claimed only if the CI lower bound > 1.0. Code:
`scripts/bootstrap.py`.

## Storage cap

≤ 32 KB added state per prefetcher (assumption pending faculty confirmation,
open decision D3). Counted by `scripts/storage_budget.py`; every byte of
added state is included.

## Prereg commit hash

`260dd69` (the commit that first added this file, on branch `teammate-b`).
