# Environment record (Tejesh C, Teammate B)

Recorded per plan section 1, Phase 1. Build and smoke evidence was produced in a
Linux-native checkout of this repository under Ubuntu WSL2.

## Pins

| Item | Value | Status |
| --- | --- | --- |
| ChampSim fork | `https://github.com/CMU-SAFARI/ChampSim` | submodule added at `extern/ChampSim` |
| ChampSim commit | `6513c5c45212ca677a9f046a51f278a70b0360f0` (15 Dec 2025) | checked out and confirmed in this workspace |
| DPC-4 reference repo | `https://github.com/CMU-SAFARI/DPC4` (HEAD seen `051684493c8439312b9c4c3af38fa25100834afa`) | reference only; not a submodule |
| Baseline config | `extern/ChampSim/dpc4/1C.fullBW.baseline.json` | SHA-256 `2510684b36693585d3ed4e186219021af9ea6564ad827377258d53403296fb6a` |
| Machine image | Ubuntu 24.04 LTS on WSL2 | build at `/home/tanishq53/p07-build` |

## Build recipe

See `docs/build_recipe.md` and `scripts/build.sh`. The vcpkg route is mandatory:
the apt route failed with `module_decl.inc` not generated (plan section 2).

## Verified build environment (8 Dec 2026)

- OS/kernel: Ubuntu 24.04 LTS, `6.6.87.2-microsoft-standard-WSL2`, x86_64.
- Compiler: `g++ (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0`; `nproc`: 18.
- ChampSim HEAD: `6513c5c45212ca677a9f046a51f278a70b0360f0`.
- vcpkg: `2024-07-10-d2dfc73769081bdd9b782d08d27794780b7a99b9`.
- Baseline config SHA-256: `2510684b36693585d3ed4e186219021af9ea6564ad827377258d53403296fb6a`.
- Baseline and five ready next-line/EIP variants compiled. The first
  compile-all attempt exposed obsolete `util.h` includes and legacy hooks;
  the project modules were converted to the pinned native class API.
  `build-variant` passed config-diff checks for all five variants.
- Baseline and EIP s64 smoke outputs: `logs/smoke/` (1 M warm-up + 1 M
  simulation instructions on `charlie_0019`).

## Remaining run status (see `docs/blockers.md`)

- The six-file pilot totals 12,694,591,330 bytes (11.82 GiB); only
  `charlie_0019` has been downloaded and size-verified. The remaining five
  traces and all full-window survey/tuning/held-out runs are pending.
