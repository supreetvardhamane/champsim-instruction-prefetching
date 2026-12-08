# Shared build recipe (Tejesh C, Teammate B — Day 1 morning sync point)

Every runner (B, C, D) uses exactly this recipe so the baseline binary, window
and config are identical everywhere. A's tasks never require a build.

```bash
# once, inside the repo
git submodule update --init --recursive extern/ChampSim
cd extern/ChampSim
git checkout 6513c5c45212ca677a9f046a51f278a70b0360f0   # pinned commit
git rev-parse HEAD                                       # must print the pin above

# toolchain via vcpkg (the apt route fails: module_decl.inc not generated)
vcpkg/bootstrap-vcpkg.sh
vcpkg/vcpkg install

# baseline build (from extern/ChampSim)
./config.sh --no-compile-all-modules dpc4/1C.fullBW.baseline.json
make -j$(nproc)
bin/1C.fullBW.baseline --help     # record real flag names in this file
```

`scripts/build.sh` runs all of the above and tees the log to
`logs/build_baseline.log`. Prefer running it over the manual commands.

## Per-variant build (used in Phase 5)

A prefetcher variant is the baseline config plus one overlay; last JSON wins
(confirm with `./config.sh --help`):

```bash
./config.sh --no-compile-all-modules --module-dir ../../modules \
    ../../configs/overlays/<variant>.json dpc4/1C.fullBW.baseline.json
make -j$(nproc)          # -> bin/<executable_name from the overlay>
```

`config.sh` reverses its positional JSON arguments internally, so pass the
overlay before the baseline for the overlay values to take effect.

`scripts/run_all.py build-variant` automates this. The config diff against the
baseline must show only `executable_name` and `L1I.prefetcher` changed
(`scripts/check_config_diff.py`).

## Run window (study-wide, identical on every machine)

- warm-up: 10,000,000 instructions
- simulation: 50,000,000 instructions
- flags: confirm exact flag spellings with `bin/1C.fullBW.baseline --help` and
  record them in `docs/env.md`; `scripts/run_all.py` uses
  `--warmup_instructions 10000000 --simulation_instructions 50000000`.
- command form: `bin/<exe> --warmup_instructions 10000000 --simulation_instructions 50000000 <trace.champsim.gz>`

## Cross-machine determinism (B owns it)

Before any machine's results are mixed, run one trace on two different
laptops with identical toolchain, then:

```bash
python3 scripts/check_determinism.py <output-dir-1> <output-dir-2>
```

If the outputs differ, stop and fix the toolchain; do not mix results.
