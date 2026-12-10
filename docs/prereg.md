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
- Original seeded pool: `random.seed(20261208)`, 40 distinct traces; no IPC
  was used to form that pool. The 12 GiB storage budget requires the pilot
  subset below. This is a documented deviation from the 20-trace full study.
- Pilot subset: the six smallest files among the seeded 40, chosen by manifest
  file size without looking at IPC: `charlie_0019`, `charlie_0007`,
  `charlie_0020`, `yankee_0079`, `delta_0003`, `yankee_0060`. Total manifest
  size: 12,694,591,330 bytes (11.82 GiB; about 11.83 GiB when rounded).
  Survey all six with the baseline.
- Pilot selection: sort the six by baseline L1I MPKI and divide into three
  contiguous strata of two. With `random.seed(20261209)`, assign one trace in
  each stratum to training and one to held-out (3/3 overall). Selection uses
  baseline numbers only. This small pilot cannot support the planned 20-trace
  quartile analysis or a broad generalization claim.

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
- EIP-style: table 64 vs 128 sets × 4 ways × confidence threshold 2.
- Cut ladder (if machine time runs short, in this order, recorded here first):
  1. drop the grid to ≤ 5 variants total;
  2. reduce to 16 traces (4/stratum, 8/8);
  3. shorten the window to 5 M / 25 M (faculty confirmation);
  4. never: remove traces after seeing results, skip the held-out run or the CIs.

## Freeze

One best ready variant per family chosen by training geomean speed-up.
Training used only the three preselected training traces. Results:

| Family | Frozen variant | Parameters | Training geomean speed-up (n=3) |
|---|---|---|---:|
| next-line | `l1i_nextline_d4` | distance 4 | 1.141417 |
| EIP-style | `l1i_eip_s64_c2` | 64 sets, confidence 2 | 1.001984 |
| FDIP-style | `l1i_fdip_L4_q32` | lookahead 4, queue 32 | 1.128146 |

The next-line geomean values were 1.123185 (d1), 1.133258 (d2), and 1.141417
(d4). The EIP values were 1.001984 (64 sets) and 1.000432 (128 sets).
FDIP geomean speed-ups were 1.124267 (L2/q16), 1.122757 (L2/q32),
1.128019 (L4/q16), and 1.128146 (L4/q32); the L4 intervals overlap.
These are small-sample tuning results, not a claim of generalization. Since
NumPy is absent from the available Python environments, `scripts/bootstrap.py`
uses the exact nonparametric bootstrap distribution for samples up to six
traces (rather than 10,000 Monte Carlo resamples); the percentile definition
and geometric-mean statistic are unchanged. The selected variants are marked
`frozen: true` in `configs/grid.yaml`. The C freeze (`1d13266`) preceded its
held-out runs. The FDIP freeze and related changes remain local and will not be
pushed without user authorization.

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

`5417af2` (the commit that records the six-trace pilot subset, seed, and split
rule on `main`; before any baseline or prefetcher simulation).
