#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${TMPDIR:-/tmp}/fdip_queue_test"
g++ -std=c++17 -Wall -Wextra -Werror \
  -I"$ROOT/modules/prefetcher/l1i_fdip" \
  "$ROOT/tests/fdip_queue_test.cc" -o "$OUT"
"$OUT"
echo "FDIP queue unit tests passed"
