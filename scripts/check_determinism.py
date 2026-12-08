#!/usr/bin/env python3
"""Determinism / cross-machine check (B owns it, plan section 10).

Compare two ChampSim output directories (or two single files). Every common
file must be byte-identical; a missing file on either side is a failure.

Usage: python3 scripts/check_determinism.py <dir-or-file-1> <dir-or-file-2>
"""
import hashlib
import sys
from pathlib import Path


def files_under(p: Path):
    if p.is_file():
        return {p.name: p}
    return {str(q.relative_to(p)): q for q in sorted(p.rglob("*")) if q.is_file()}


def sha(p: Path):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    a = files_under(Path(sys.argv[1]))
    b = files_under(Path(sys.argv[2]))
    problems = []
    for name in sorted(set(a) | set(b)):
        if name not in a or name not in b:
            problems.append(f"MISSING {name}")
        elif sha(a[name]) != sha(b[name]):
            problems.append(f"DIFFER {name}")
    for p in problems:
        print(p)
    if problems:
        raise SystemExit(f"NOT deterministic: {len(problems)} problem file(s)")
    print(f"OK: {len(a)} file(s) byte-identical — safe to mix results")


if __name__ == "__main__":
    main()
