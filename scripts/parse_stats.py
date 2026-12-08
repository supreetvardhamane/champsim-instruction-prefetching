#!/usr/bin/env python3
"""Normalize raw per-run ChampSim JSON statistics to a trace metrics CSV."""
import argparse
import csv
import json
from pathlib import Path


def walk_find(obj, keys):
    if isinstance(obj, dict):
        for key, value in obj.items():
            if key in keys:
                yield key, value
            yield from walk_find(value, keys)
    elif isinstance(obj, list):
        for value in obj:
            yield from walk_find(value, keys)


def first_stat(data, names):
    for _, value in walk_find(data, set(names)):
        if isinstance(value, (int, float)):
            return float(value)
    raise KeyError(f"none of statistics {names} found")


def parse_file(path):
    data = json.loads(path.read_text())
    # ChampSim's JSON schema at the pinned revision is a one-element list
    # containing a Simulation object, with ROI counters under `roi`.
    # Read L1I demand misses and prefetch counts from that exact cache so we do
    # not accidentally pick the LLC's prefetch counters during recursive search.
    simulation = data[0] if isinstance(data, list) else data
    roi = simulation.get("roi", simulation.get("sim", simulation))
    cores = roi.get("cores")
    l1i = roi.get("cpu0_L1I")
    if cores and l1i:
        core = cores[0]

        def counter(value):
            if isinstance(value, list):
                return float(sum(value))
            if isinstance(value, (int, float)):
                return float(value)
            return None

        instructions = counter(core.get("instructions"))
        cycles = counter(core.get("cycles"))
        load = l1i.get("LOAD", {})
        l1i_misses = counter(load.get("miss"))
        issued = counter(l1i.get("prefetch issued"))
        useful = counter(l1i.get("useful prefetch"))
        if None in (instructions, cycles, l1i_misses):
            raise KeyError(f"missing core or L1I counters in {path}")
        issued = issued or 0.0
        useful = useful or 0.0
        return {"instructions": instructions, "cycles": cycles,
                "ipc": instructions / cycles,
                "l1i_misses": l1i_misses,
                "l1i_mpki": 1000 * l1i_misses / instructions,
                "pf_issued": issued, "pf_useful": useful,
                "accuracy": useful / issued if issued else 0.0}

    # Retain compatibility with older or alternate ChampSim JSON schemas.
    instructions = first_stat(data, ("instructions", "instructions_retired", "retired_instructions"))
    cycles = first_stat(data, ("cycles", "cpu_cycles"))
    l1i_misses = first_stat(data, ("L1I_misses", "l1i_misses", "L1I_TOTAL_MISS"))
    issued = next((v for _, v in walk_find(data, {"pf_issued", "prefetch_requested"}) if isinstance(v, (int, float))), 0)
    useful = next((v for _, v in walk_find(data, {"pf_useful", "prefetch_useful"}) if isinstance(v, (int, float))), 0)
    return {"instructions": instructions, "cycles": cycles, "ipc": instructions / cycles,
            "l1i_misses": l1i_misses, "l1i_mpki": 1000 * l1i_misses / instructions,
            "pf_issued": issued, "pf_useful": useful,
            "accuracy": useful / issued if issued else 0.0}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("raw_dir", type=Path)
    p.add_argument("--output", type=Path, default=Path("results/csv/metrics.csv"))
    p.add_argument("--selected", type=Path, help="optional trace,split CSV")
    args = p.parse_args()
    records = []
    for path in sorted(args.raw_dir.rglob("*.json")):
        # Raw data must identify trace and prefetcher in parent directories.
        metrics = parse_file(path)
        metrics.update(trace=path.parent.name, prefetcher=path.parent.parent.name, source=str(path))
        records.append(metrics)
    baseline = {r["trace"]: r for r in records if r["prefetcher"].lower() == "baseline"}
    split_by_trace = {}
    if args.selected:
        with args.selected.open(newline="") as f:
            split_by_trace = {row["name"]: row.get("split", "") for row in csv.DictReader(f)}
    for row in records:
        row["split"] = split_by_trace.get(row["trace"], "")
        base = baseline.get(row["trace"])
        if base:
            row["speedup"] = row["ipc"] / base["ipc"]
            row["baseline_l1i_mpki"] = base["l1i_mpki"]
            row["coverage"] = ((base["l1i_misses"] - row["l1i_misses"]) / base["l1i_misses"]
                                if base["l1i_misses"] else 0.0)
        else:
            row["speedup"] = ""
            row["baseline_l1i_mpki"] = ""
            row["coverage"] = ""
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if not records:
        raise SystemExit(f"No raw JSON statistics found under {args.raw_dir}")
    with args.output.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)


if __name__ == "__main__":
    main()
