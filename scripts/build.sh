#!/usr/bin/env bash
# Tejesh C (Teammate B): build the DPC-4 baseline ChampSim binary (vcpkg route, pinned commit).
# Usage: bash scripts/build.sh           (from the repo root)
# Log:   logs/build_baseline.log (tee'd by the caller: bash scripts/build.sh 2>&1 | tee logs/build_baseline.log)
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CS="$REPO_ROOT/extern/ChampSim"
PIN="6513c5c45212ca677a9f046a51f278a70b0360f0"

git -C "$REPO_ROOT" submodule update --init --recursive extern/ChampSim

cd "$CS"
current="$(git rev-parse HEAD)"
if [ "$current" != "$PIN" ]; then
    echo "checking out pinned commit $PIN (was $current)"
    git checkout "$PIN"
fi
echo "champsim HEAD: $(git rev-parse HEAD)"
echo "config sha256: $(sha256sum dpc4/1C.fullBW.baseline.json)"

if [ ! -x vcpkg/vcpkg ]; then
    vcpkg/bootstrap-vcpkg.sh
fi
vcpkg/vcpkg install

./config.sh --no-compile-all-modules dpc4/1C.fullBW.baseline.json
python3 "$REPO_ROOT/scripts/fix_cpu_cache_bindings.py" "$CS/.csconfig/core_inst.cc.inc"
make -j"$(nproc)"

echo "--- smoke: --help (records real flag names) ---"
bin/1C.fullBW.baseline --help || true
echo "build OK: $(ls -l bin/1C.fullBW.baseline)"
