# Environment record (Tejesh C, Teammate B)

Recorded per plan section 1, Phase 1. Everything below is either verified in this
repository or explicitly marked BLOCKED. No build has been run in this workspace
yet; this file is updated when it is.

## Pins

| Item | Value | Status |
| --- | --- | --- |
| ChampSim fork | `https://github.com/CMU-SAFARI/ChampSim` | submodule added at `extern/ChampSim` |
| ChampSim commit | `6513c5c45212ca677a9f046a51f278a70b0360f0` (15 Dec 2025) | to run `git rev-parse HEAD` in the submodule and confirm after checkout |
| DPC-4 reference repo | `https://github.com/CMU-SAFARI/DPC4` (HEAD seen `051684493c8439312b9c4c3af38fa25100834afa`) | reference only; not a submodule |
| Baseline config | `extern/ChampSim/dpc4/1C.fullBW.baseline.json` (sha256 recorded after checkout) | pending checkout |
| Machine image | Ubuntu 22.04 (WSL2) or identical native image for every runner | to record per runner |

## Build recipe

See `docs/build_recipe.md` and `scripts/build.sh`. The vcpkg route is mandatory:
the apt route failed with `module_decl.inc` not generated (plan section 2).

## BLOCKED items (see `docs/blockers.md`)

- BLOCKED: `curl -I https://traces.rbera.com/dpc4/manifest.txt` has not been
  executed from a networked machine in this workspace; run it before Phase 2.
- BLOCKED: ChampSim has not been built in this workspace; compiler, `nproc`
  and `bin/1C.fullBW.baseline --help` output are not yet recorded.

## Fill in after the first successful build

```
date:
os:            (uname -a)
compiler:      (g++ --version | head -1)
nproc:
champsim HEAD: (git -C extern/ChampSim rev-parse HEAD)
dpc4 HEAD:     (not vendored; recorded for reference)
vcpkg:         (vcpkg/vcpkg version)
config sha256: (sha256sum extern/ChampSim/dpc4/1C.fullBW.baseline.json)
build log:     logs/build_baseline.log
```
