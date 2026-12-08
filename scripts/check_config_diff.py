#!/usr/bin/env python3
"""Verify a variant's merged ChampSim config differs from the baseline only in
the allowed fields: `executable_name` and `L1I.prefetcher` (plan rule 3).

Usage:
  python3 scripts/check_config_diff.py <baseline.json> <variant.json>
Exit 0 = clean; exit 1 with a report of every disallowed difference otherwise.
"""
import json
import sys

ALLOWED = {("executable_name",), ("L1I", "prefetcher")}


def flatten(obj, prefix=()):
    out = {}
    if isinstance(obj, dict):
        for key, value in obj.items():
            out.update(flatten(value, prefix + (key,)))
    else:
        out[prefix] = obj
    return out


def deep_merge(base, overlay):
    """Apply a sparse ChampSim overlay recursively to baseline JSON."""
    result = dict(base)
    for key, value in overlay.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    with open(sys.argv[1]) as f:
        base_config = json.load(f)
    base = flatten(base_config)
    with open(sys.argv[2]) as f:
        overlay = json.load(f)
    var = flatten(deep_merge(base_config, overlay))

    bad = []
    for key in sorted(set(base) | set(var)):
        b, v = base.get(key), var.get(key)
        if b != v and key not in ALLOWED:
            path = ".".join(key)
            bad.append(f"{path}: baseline={b!r} variant={v!r}")
    changed = [k for k in sorted(set(base) | set(var))
               if base.get(k) != var.get(k)]
    print("changed fields:", ", ".join(".".join(k) for k in changed) or "(none)")
    if bad:
        print("DISALLOWED DIFFERENCES:")
        print("\n".join(bad))
        raise SystemExit(1)
    print("OK: only executable_name and L1I.prefetcher differ from the baseline")


if __name__ == "__main__":
    main()
