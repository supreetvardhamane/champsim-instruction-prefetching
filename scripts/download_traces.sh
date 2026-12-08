#!/usr/bin/env bash
# Phase 2: download the candidate traces (B-owned).
# Resumable: aria2c or curl. Verifies sizes against the manifest.
# Usage: bash scripts/download_traces.sh <dest-dir> [url-file]
#   dest-dir defaults to $TRACES_DIR (needs ~12 GiB free; use WSL ext4, not the repo drive).
#   url-file defaults to traces/urls_candidates.txt (the 40-trace survey pool).
set -u
DEST="${1:-${TRACES_DIR:-$HOME/traces/dpc4}}"
CALLER_DIR="$PWD"
REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
URLS="${2:-$REPO_ROOT/traces/urls_candidates.txt}"
BASE="https://traces.rbera.com/dpc4/"
MANIFEST="${MANIFEST:-$REPO_ROOT/traces/manifest.txt}"

case "$DEST" in /*) ;; *) DEST="$CALLER_DIR/$DEST" ;; esac
case "$URLS" in /*) ;; *) URLS="$CALLER_DIR/$URLS" ;; esac
case "$MANIFEST" in /*) ;; *) MANIFEST="$CALLER_DIR/$MANIFEST" ;; esac

mkdir -p "$DEST"; cd "$DEST"
fail=0
while read -r url; do
    url="${url%%$'\r'}"
    [ -z "$url" ] && continue
    rel="${url#"$BASE"}"                  # gtrace_v2/suite/name.champsim.gz
    expected="$(awk -F '\t' -v path="$rel" '$1 == path { print $2; exit }' "$MANIFEST")"
    if [ -z "$expected" ]; then
        echo "FAIL $rel: no size in manifest"; fail=1; continue
    fi
    if [ -f "$rel" ]; then
        actual="$(wc -c < "$rel" | tr -d ' ')"
        if [ "$actual" = "$expected" ]; then
            echo "SKIP verified $rel ($actual bytes)"
            continue
        elif [ "$actual" -gt "$expected" ]; then
            echo "FAIL $rel: existing file is larger than manifest ($actual > $expected)"
            fail=1
            continue
        else
            echo "RESUME $rel ($actual / $expected bytes)"
        fi
    fi
    mkdir -p "$(dirname "$rel")"
    if command -v aria2c >/dev/null 2>&1; then
        aria2c -c -x 16 -s 16 -q --dir="$(dirname "$rel")" -o "$(basename "$rel")" "$url" \
            || { echo "FAIL $rel"; fail=1; }
    elif command -v curl >/dev/null 2>&1; then
        curl -fL -C - --connect-timeout 30 --speed-time 60 --speed-limit 1024 \
            --retry 5 --retry-all-errors --output "$rel" "$url" \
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
