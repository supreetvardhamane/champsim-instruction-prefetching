#!/usr/bin/env bash
# Phase 2: download the candidate traces (B-owned).
# Resumable: aria2c or curl. Verifies sizes against the manifest.
# Usage: bash scripts/download_traces.sh <dest-dir> [url-file]
#   dest-dir defaults to $TRACES_DIR (needs ~12 GiB free; use WSL ext4, not the repo drive).
#   url-file defaults to traces/urls_candidates.txt (the 40-trace survey pool).
set -u
DEST="${1:-${TRACES_DIR:-$HOME/traces/dpc4}}"
REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
URLS="${2:-$REPO_ROOT/traces/urls_candidates.txt}"
BASE="https://traces.rbera.com/dpc4/"
MANIFEST="${MANIFEST:-$REPO_ROOT/traces/manifest.txt}"

mkdir -p "$DEST"; cd "$DEST"
fail=0
while read -r url; do
    url="${url%%$'\r'}"
    [ -z "$url" ] && continue
    rel="${url#"$BASE"}"                  # gtrace_v2/suite/name.champsim.gz
    [ -f "$rel" ] && echo "SKIP $rel" && continue
    mkdir -p "$(dirname "$rel")"
    if command -v aria2c >/dev/null 2>&1; then
        aria2c -c -x 16 -s 16 -q --dir="$(dirname "$rel")" -o "$(basename "$rel")" "$url" \
            || { echo "FAIL $rel"; fail=1; }
    elif command -v curl >/dev/null 2>&1; then
        curl -fL -C - --retry 3 --output "$rel" "$url" \
            || { echo "FAIL $rel"; fail=1; }
    else
        echo "FAIL $rel: install aria2c or curl"; fail=1
    fi
done < "$URLS"
echo "download pass done (fail=$fail)"

python3 - "$MANIFEST" "$DEST" "$URLS" <<'EOF'
import sys, pathlib
manifest, dest, url_file = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
sizes = {}
for line in manifest.open():
    if line.startswith("gtrace_v2/"):
        cols = line.rstrip("\n").split("\t")
        if len(cols) >= 5 and cols[1].isdigit():
            sizes[cols[0]] = int(cols[1])
urls = url_file.read_text().split()
bad = 0
for u in urls:
    rel = u.split("/dpc4/", 1)[1]
    p = dest / rel
    if not p.exists():
        print(f"MISSING {rel}"); bad += 1
    elif p.stat().st_size != sizes.get(rel):
        print(f"SIZE MISMATCH {rel}: {p.stat().st_size} != {sizes.get(rel)}"); bad += 1
print("OK: all traces size-verified" if bad == 0 else f"{bad} problems")
sys.exit(1 if bad else 0)
EOF
exit $fail
