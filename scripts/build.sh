#!/usr/bin/env bash
# Tejesh C (Teammate B): build the DPC-4 baseline ChampSim binary (vcpkg route, pinned commit).
# Usage: bash scripts/build.sh           (from the repo root)
# Log:   logs/build_baseline.log (tee'd by the caller: bash scripts/build.sh 2>&1 | tee logs/build_baseline.log)
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CS="$REPO_ROOT/extern/ChampSim"
PIN="6513c5c45212ca677a9f046a51f278a70b0360f0"

if [ ! -d "$CS/.git" ] && [ ! -f "$CS/.git" ]; then
    git -C "$REPO_ROOT" submodule update --init extern/ChampSim
fi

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

./config.sh --module-dir "$REPO_ROOT/modules" dpc4/1C.fullBW.baseline.json
make -j"$(nproc)"

echo "--- smoke: --help (records real flag names) ---"
bin/1C.fullBW.baseline --help || true
echo "build OK: $(ls -l bin/1C.fullBW.baseline)"
