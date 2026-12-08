#!/usr/bin/env python3
"""Calculate declared prefetcher storage from entries and bits per entry."""
import argparse
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("docs/storage_budget.md"))
    parser.add_argument("--cap-kib", type=int, default=32)
    args = parser.parse_args()
    rows = [("next-line", "No persistent algorithmic state", 0, True)]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w") as f:
        f.write("# Prefetcher storage budget\n\n")
        f.write(f"Declared cap: {args.cap_kib} KiB per prefetcher. Counts below are calculated from declared structures; runtime/compiler overhead is excluded.\n\n")
        f.write("| Family | Structure | Declared bytes | Within cap? |\n|---|---|---:|:---:|\n")
        for name, detail, size, fits in rows:
            f.write(f"| {name} | {detail} | {size} | {'yes' if fits else 'no'} |\n")
        f.write("\nOnly the next-line family is included because it is Teammate A's assigned module. FDIP and EIP entries must be added from the implemented structures and exact bit widths before claiming a total project storage comparison.\n")


if __name__ == "__main__":
    main()
