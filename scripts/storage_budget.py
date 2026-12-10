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
    for depth in (16, 32):
        # Fixed tags plus minimal bit widths for FIFO/ring indices and sizes.
        cursor_bits = ((depth - 1).bit_length() + depth.bit_length()
                       + 6 + 7)
        total_bits = (64 + depth) * 64 + cursor_bits
        total_bytes = (total_bits + 7) // 8
        rows.append((f"FDIP q{depth}",
                     f"{depth} FIFO tags + 64 recent tags + {cursor_bits} cursor/size bits",
                     total_bytes))
    # Logical bit accounting follows the fields in l1i_eip.h, excluding
    # compiler padding and the ChampSim/runtime objects common to all modules.
    entry_bits = 64 + 1 + 2 * (64 + 8 + 1)  # source, valid, two (dest, confidence, valid)
    for sets in (64, 128):
        total_bits = sets * 4 * entry_bits
        total_bytes = (total_bits + 7) // 8
        rows.append((f"EIP s{sets} c2", (
            f"{sets} sets × 4 ways × {entry_bits} bits "
            "(source tag, valid bit, two destination tags/confidence/valid)"
        ), total_bytes))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as f:
        f.write("# Prefetcher storage budget\n\n")
        f.write(f"Declared cap: {args.cap_kib} KiB per prefetcher. Counts below are calculated from declared structures; runtime/compiler overhead is excluded.\n\n")
        f.write("| Family | Structure | Declared bytes | Within cap? |\n|---|---|---:|:---:|\n")
        for name, detail, size in rows:
            f.write(f"| {name} | {detail} | {size} | {'yes' if size <= cap_bytes else 'no'} |\n")
        f.write("\nCounts use logical field widths and round each complete implementation up to a byte; compiler padding and ChampSim/runtime overhead are excluded. FDIP counts its fixed FIFO and recent-block ring; EIP uses 64-bit block numbers, 8-bit confidence fields, and explicit valid bits. These are declared algorithmic-state estimates, not measured binary footprints.\n")


if __name__ == "__main__":
    main()
