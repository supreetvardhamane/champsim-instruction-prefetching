#!/usr/bin/env python3
"""Correct DPC-4 CPU cache indices in generated ChampSim C++.

At pinned ChampSim 6513c5c, `build<CACHE>` stores the configured cache list in
reverse order. The generated O3_CPU builder uses indices based on the original
order, which binds its `l1i` pointer to the ITLB. The pointer is used for
instruction-prefetcher branch callbacks, so fix the L1I/L1D bandwidth indices
after config.sh and before compiling.
"""
import argparse
import re
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "generated",
        nargs="?",
        type=Path,
        default=Path("extern/ChampSim/.csconfig/core_inst.cc.inc"),
    )
    args = parser.parse_args()
    path = args.generated
    text = path.read_text(encoding="utf-8")

    start = text.index("\ncaches {")
    end = text.index("\n},\ncores", start)
    cache_block = text[start:end]
    names = re.findall(r'\.name\("([^"]+)"\)', cache_block)
    if not names:
        raise SystemExit(f"no configured caches found in {path}")

    def reversed_cache_index(name):
        try:
            return len(names) - 1 - names.index(name)
        except ValueError as exc:
            raise SystemExit(f"{name} not found in generated cache list") from exc

    replacements = {
        "l1i": reversed_cache_index("cpu0_L1I"),
        "l1d_bandwidth": reversed_cache_index("cpu0_L1D"),
        "l1i_bandwidth": reversed_cache_index("cpu0_L1I"),
    }
    for field, index in replacements.items():
        pattern = re.compile(
            rf"(\.{field}\([^\n]*std::next\(std::begin\(caches\), )\d+(\)\)[^\n]*\))"
        )
        text, count = pattern.subn(rf"\g<1>{index}\g<2>", text, count=1)
        if count != 1:
            raise SystemExit(f"expected one generated .{field}(...) cache index in {path}")

    path.write_text(text, encoding="utf-8")
    print("corrected generated cache bindings:", ", ".join(
        f"{field}={index}" for field, index in replacements.items()))


if __name__ == "__main__":
    main()
