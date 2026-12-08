#!/usr/bin/env bash
# ONE command: build -> survey -> select -> report -> tune -> parse -> figures.
# (heldout runs separately after the freeze commit: python3 scripts/run_all.py heldout)
# Reproducible from a fresh clone: git submodule update --init, then this script.
# Usage: bash run_all.sh 2>&1 | tee logs/reproduce_test.log
set -euo pipefail
cd "$(dirname "$0")"

python3 scripts/run_all.py all "$@"
echo "=== pipeline done: survey/selection/report/tuning/analysis ==="
echo "Next: review training results, freeze (scripts/run_all.py freeze),"
echo "then: python3 scripts/run_all.py heldout"
