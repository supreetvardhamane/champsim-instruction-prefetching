#!/usr/bin/env python3
"""Calculate declared prefetcher storage from entries and bits per entry."""
import argparse
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("docs/storage_budget.md"))
    parser.add_argument("--cap-kib", type=int, default=32)
    args = parser.parse_args()
    cap_bytes = args.cap_kib * 1024
    rows = [("next-line", "No persistent algorithmic state", 0)]
    # Logical bit accounting follows the fields in l1i_eip.cc, excluding
    # compiler padding and the ChampSim/runtime objects common to all modules.
    history_bits = 64 + 64 + 1  # block tag, tick, valid
    pending_bits = 64 + 64 + 1  # block tag, miss-start tick, valid
    entry_bits = 64 + 1 + 2 * (64 + 8 + 1)  # source, valid, two (dest, confidence, valid)
    for sets in (64, 128):
        total_bits = sets * 4 * entry_bits + 64 * history_bits + 16 * pending_bits
        total_bytes = (total_bits + 7) // 8
        rows.append((f"EIP s{sets} c2", (
            f"{sets} sets × 4 ways × {entry_bits} bits; "
            f"64-entry history ({history_bits} bits/entry); "
            f"16-entry pending-miss table ({pending_bits} bits/entry)"
        ), total_bytes))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w") as f:
        f.write("# Prefetcher storage budget\n\n")
        f.write(f"Declared cap: {args.cap_kib} KiB per prefetcher. Counts below are calculated from declared structures; runtime/compiler overhead is excluded.\n\n")
        f.write("| Family | Structure | Declared bytes | Within cap? |\n|---|---|---:|:---:|\n")
        for name, detail, size in rows:
            f.write(f"| {name} | {detail} | {size} | {'yes' if size <= cap_bytes else 'no'} |\n")
        f.write("\nCounts use logical field widths and round each complete implementation up to a byte; compiler padding and ChampSim/runtime overhead are excluded. EIP uses 64-bit block numbers and ticks, 8-bit confidence fields, and explicit valid bits. This is a declared algorithmic-state estimate, not a measured binary footprint. FDIP accounting is pending its implementation.\n")


if __name__ == "__main__":
    main()
