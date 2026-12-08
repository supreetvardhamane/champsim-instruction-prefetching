#!/usr/bin/env python3
"""Phase 2 step 2: seeded draw of 40 distinct gtrace_v2 candidate traces.

Rule (docs/prereg.md): random.seed(20261208), draw 40 distinct gtrace_v2
trace names from the manifest. No IPC or prefetcher result influences the
draw. Output: traces/candidates.txt (trace names) and traces/urls_selected.txt
(absolute download URLs).

Usage: python3 scripts/draw_candidates.py [manifest] [n]
"""
import random
import sys
import pathlib

MANIFEST = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "traces/manifest.txt")
N = int(sys.argv[2]) if len(sys.argv) > 2 else 40
BASE = "https://traces.rbera.com/dpc4/"
SEED = 20261208  # fixed in docs/prereg.md before any run

rows = []
with MANIFEST.open() as f:
    for line in f:
        line = line.rstrip("\n")
        if not line or line.startswith("#"):
            continue
        cols = line.split("\t")
        if len(cols) < 5 or not cols[1].isdigit():
            continue
        path, size = cols[0], int(cols[1])
        if path.startswith("gtrace_v2/"):
            rows.append((path, size))

names = [p for p, _ in rows]
random.seed(SEED)
chosen = random.sample(names, N)

outdir = MANIFEST.parent
(outdir / "candidates.txt").write_text(
    "\n".join(sorted(chosen)) + "\n", encoding="utf-8")
# candidates: the 40-trace survey pool (used by download_traces.sh).
(outdir / "urls_candidates.txt").write_text(
    "\n".join(BASE + c for c in sorted(chosen)) + "\n", encoding="utf-8")
# urls_selected.txt is reserved for the final 20; scripts/select_traces.py writes it.

total = sum(size for p, size in rows if p in set(chosen))
print(f"manifest gtrace_v2 traces: {len(rows)}")
print(f"seed {SEED}: drew {N} candidates")
print(f"download size: {total/2**30:.1f} GiB")
