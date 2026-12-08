# ABL2 Project P07: L1I instruction prefetching

This repository is the implementation workspace for comparing next-line, FDIP-style, and entangling-style L1I prefetchers on DPC-4 `gtrace_v2` traces. It is an empirical study; the FDIP and EIP implementations are planned approximations and must document their deviations.

## Current status

Teammates A and B's implementation and handoff notes are merged. Teammate C's EIP and next-line variants compile against the pinned ChampSim API. A generated CPU cache-binding bug routed L1I callbacks to the ITLB; `scripts/fix_cpu_cache_bindings.py` corrects the generated binding after configuration. Corrected 1 M warm-up + 1 M smoke runs on `charlie_0019` now show nonzero prefetches and differing metrics across the baseline and five ready variants; EIP activation checks also passed on all three selected training traces. All six pilot traces pass manifest-size and gzip integrity checks, and all completed the 10 M + 50 M baseline survey. The six-trace baseline varies from IPC 0.425 to 1.096 and L1I MPKI 4.14 to 15.36. The full training grid is running; full-window comparisons and conclusions remain pending. Do not treat `tests/dummy_metrics.csv` as experiment data.

## Layout

- `modules/prefetcher/l1i_nextline/`: next-line module source.
- `modules/prefetcher/l1i_eip/`: entangling-style module source; two generated variants are under `modules/prefetcher/l1i_eip_s*/`.
- `scripts/`: storage accounting, raw-stat normalization, bootstrap summary, and plot generation.
- `tests/dummy_metrics.csv`: synthetic data for checking expected CSV shape only; never copy it into `results/`.
- `docs/`: walkthrough, literature verification notes, cautious gap statement, and report assembly guidance.
- `results/`: reserved for authentic raw and derived outputs.

## Analysis commands

From this directory, after installing Python dependencies (`numpy`, `pandas`, `matplotlib`) and producing genuine inputs:

```sh
python3 scripts/storage_budget.py
python3 scripts/parse_stats.py results/raw --output results/csv/metrics.csv
python3 scripts/bootstrap.py results/csv/speedups.csv
python3 scripts/make_figures.py results/csv/metrics.csv
```

The bootstrap input must contain `prefetcher,split,speedup`; speed-ups must be positive and are resampled by trace. The plotting script expects normalized CSV columns. Verify ChampSim's actual JSON schema before interpreting parsed values. Accuracy and coverage need to use the project metric definitions and authentic counters.

## ChampSim integration

The module source follows the hook contract in the implementation plan. Compile it only after comparing signatures and address helpers with the pinned ChampSim commit. The assumed line size is 64 bytes and must match the generated L1I configuration. Build logs, exact commands, environment/commit hashes, and config diffs belong in `logs/` and `docs/`.

## Research integrity

Record commands in `logs/commands.log`. Never invent numbers, traces, hashes, runtimes, citations, or student hours. Mark unavailable work `BLOCKED` in `docs/blockers.md`. AI assistance must be declared in the student's final report.
