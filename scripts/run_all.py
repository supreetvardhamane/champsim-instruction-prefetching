#!/usr/bin/env python3
"""One-command driver (Tejesh C, Teammate B): build -> survey -> select -> report ->
tune -> freeze -> held-out -> parse -> figures.

Design rules (plan section 4, phases 1-6):
  * idempotent: a run is skipped if its output JSON already exists — raw
    outputs are never overwritten;
  * parallel: --jobs concurrent simulations (default: all cores minus one);
  * every command is appended to logs/commands.log;
  * pending variants (FDIP until D lands it) are skipped with a
    notice, never silently.

Stages:
  build          build the baseline binary via scripts/build.sh
  build-variant  build every ready grid variant (config.sh overlay + make)
  survey         run the baseline on the 40 candidate traces
  select         run scripts/select_traces.py (needs the survey)
  report         run scripts/baseline_report.py
  tune           run every ready variant on the 10 training traces
  freeze         mark frozen variants in configs/grid.yaml (manual review,
                 then commit — run_all refuses heldout without a frozen set)
  heldout        run the frozen variants on the 10 held-out traces
  parse          run scripts/parse_stats.py over results/raw
  figures        run scripts/make_figures.py
  all            build, survey, select, report, tune, parse, figures
                 (heldout only after freezing)

Usage: python3 scripts/run_all.py <stage> [--jobs N] [--traces-dir DIR]
       (run from the repo root)
"""
import argparse
import concurrent.futures
import json
import os
import shlex
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CS = REPO / "extern" / "ChampSim"
WARMUP = 10_000_000
SIM = 50_000_000            # confirm flag spellings with the binary's --help
TRACES_DIR = Path(os.environ.get("TRACES_DIR", str(Path.home() / "traces/dpc4")))
RESULTS = REPO / "results" / "raw"
LOG = REPO / "logs" / "commands.log"

# ---------------------------------------------------------------- grid YAML ---

def parse_grid(path):
    """Minimal parser for configs/grid.yaml (list of flat - items)."""
    variants, current = [], None
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line == "variants:":
            continue
        if line.startswith("- "):
            current = {}
            variants.append(current)
            line = line[2:]
        if current is None or ":" not in line:
            continue
        key, value = line.split(":", 1)
        current[key.strip()] = value.strip()
    for v in variants:
        v["frozen"] = v.get("frozen", "false") == "true"
        v["status"] = v.get("status", "pending")
    return variants

# --------------------------------------------------------------- utilities ---

def log(command, cwd=None):
    stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    with LOG.open("a", encoding="utf-8") as f:
        f.write(f"{stamp}  {command}"
                + (f"  [cwd: {cwd}]" if cwd else "") + "\n")


def deep_merge(base, overlay):
    """Recursively apply a sparse variant overlay to the baseline config."""
    result = dict(base)
    for key, value in overlay.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def trace_path(name):
    p = TRACES_DIR / name
    if not p.exists():
        raise FileNotFoundError(
            f"{p} not found — set TRACES_DIR or download the trace "
            f"(scripts/download_traces.sh)")
    return p


def selected(split=None):
    import csv
    with (REPO / "traces/selected.csv").open(newline="") as f:
        rows = [r for r in csv.DictReader(f)
                if split is None or r["split"] == split]
    if not rows:
        raise SystemExit("traces/selected.csv missing/empty — run the survey "
                         "and `select` stages first")
    return rows


def candidates():
    return [l.strip() for l in
            (REPO / "traces/candidates.txt").read_text().splitlines() if l.strip()]


def one_run(exe, variant_dir_name, trace_name, exe_dir):
    """Run one simulation inside its final results directory; skip if done."""
    # Trace manifests store relative paths, but result folders and parser
    # metadata use only the unique trace basename.
    stem = Path(trace_name).name
    if stem.endswith(".champsim.gz"):
        stem = stem[: -len(".champsim.gz")]
    outdir = RESULTS / variant_dir_name / stem
    outdir.mkdir(parents=True, exist_ok=True)
    json_out = outdir / f"{variant_dir_name}__{stem}.json"
    if json_out.exists():                    # idempotence: never re-run/overwrite
        return f"SKIP {variant_dir_name}/{trace_name}"
    cmd = [str(exe_dir / "bin" / exe),
           "--warmup-instructions", str(WARMUP),
           "--simulation-instructions", str(SIM),
           "--json", str(json_out),
           str(trace_path(trace_name))]
    log(" ".join(map(str, cmd)), cwd=str(outdir))
    proc = subprocess.run(cmd, cwd=str(outdir), capture_output=True, text=True)
    (outdir / "stdout.txt").write_text(proc.stdout, encoding="utf-8")
    (outdir / "stderr.txt").write_text(proc.stderr, encoding="utf-8")
    if proc.returncode != 0 or not json_out.exists():
        return (f"FAIL {variant_dir_name}/{trace_name} "
                f"(rc={proc.returncode}); see {outdir/'stderr.txt'}")
    return f"OK   {variant_dir_name}/{trace_name}"


def run_many(jobs, pairs, exe_dir):
    """pairs: (exe, variant_name, trace_name); parallel, unordered."""
    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool:
        futures = {pool.submit(one_run, exe, v, t, exe_dir): (v, t)
                   for exe, v, t in pairs}
        failures = 0
        for fut in concurrent.futures.as_completed(futures):
            msg = fut.result()
            print(msg, flush=True)
            if msg.startswith("FAIL"):
                failures += 1
    if failures:
        raise SystemExit(f"{failures} run(s) failed — inspect results/raw")


def ready(variants, want_frozen=None):
    out = []
    for v in variants:
        if v["status"] != "ready":
            print(f"NOTE: skipping {v['name']} (status: {v['status']},"
                  f" owner: {v.get('owner', '-')})")
            continue
        if want_frozen is not None and v["frozen"] != want_frozen:
            continue
        out.append(v)
    return out

# ------------------------------------------------------------------ stages ---

def stage_build(_):
    cmd = f"bash {shlex.quote(str(REPO / 'scripts/build.sh'))}"
    log(cmd)
    rc = subprocess.run(["bash", str(REPO / "scripts/build.sh")],
                         cwd=str(REPO)).returncode
    if rc:
        raise SystemExit(f"build failed (rc={rc}); log: logs/build_baseline.log")


def stage_build_variant(args):
    gen = [sys.executable, str(REPO / "scripts/gen_variants.py")]
    log(" ".join(gen)); subprocess.run(gen, check=True)
    variants = [v for v in parse_grid(REPO / "configs/grid.yaml")
                if v["status"] == "ready"]
    for v in variants:
        overlay = REPO / v["overlay"]
        # ChampSim's module merge and executable-name precedence run in
        # opposite directions after config.sh reverses its input list. Build
        # one fully merged JSON so the named variant and its L1I module are
        # both guaranteed to be selected.
        baseline_path = CS / "dpc4/1C.fullBW.baseline.json"
        merged_path = REPO / "build" / "configs" / f"{v['name']}.json"
        merged_path.parent.mkdir(parents=True, exist_ok=True)
        merged = deep_merge(json.loads(baseline_path.read_text(encoding="utf-8")),
                            json.loads(overlay.read_text(encoding="utf-8")))
        merged_path.write_text(json.dumps(merged, indent=2) + "\n", encoding="utf-8")
        cmd = (f"./config.sh --no-compile-all-modules --module-dir "
               f"{REPO / 'modules'} {merged_path}")
        log(cmd, cwd=str(CS))
        rc = subprocess.run(["./config.sh", "--no-compile-all-modules",
                             "--module-dir", str(REPO / "modules"),
                             str(merged_path)], cwd=str(CS)).returncode
        if rc:
            raise SystemExit(f"config.sh failed for {v['name']}")
        binding_fix = [sys.executable,
                       str(REPO / "scripts/fix_cpu_cache_bindings.py"),
                       str(CS / ".csconfig" / "core_inst.cc.inc")]
        log(" ".join(binding_fix))
        subprocess.run(binding_fix, cwd=str(REPO), check=True)
        generated = CS / ".csconfig" / "core_inst.cc.inc"
        generated_text = generated.read_text(encoding="utf-8")
        l1i_start = generated_text.find('.name("cpu0_L1I")')
        l2_start = generated_text.find('.name("cpu0_L2C")', l1i_start + 1)
        l1i_block = generated_text[l1i_start:l2_start] if l1i_start >= 0 and l2_start > l1i_start else ""
        expected_module = json.loads(overlay.read_text(encoding="utf-8"))["L1I"]["prefetcher"]
        if f".prefetcher<class {expected_module}>()" not in l1i_block:
            raise SystemExit(
                f"generated L1I config for {v['name']} does not use {expected_module}; "
                f"inspect {generated}")
        # This pinned ChampSim Makefile does not emit header dependencies for
        # external module objects. Remove only this variant's ignored object
        # files so changes to a shared module header cannot leave a stale .o.
        module_objects = (CS / ".csconfig" / "modules" / "externUPdir_UPdir" /
                          "modules" / "prefetcher" / v["name"])
        if module_objects.exists():
            for obj in module_objects.glob("*.o"):
                obj.unlink()
        rc = subprocess.run(["make", "-j", str(args.jobs)], cwd=str(CS)).returncode
        if rc:
            raise SystemExit(f"make failed for {v['name']}")
        diff = subprocess.run(
            [sys.executable, str(REPO / "scripts/check_config_diff.py")]
            + [str(CS / "dpc4/1C.fullBW.baseline.json"), str(overlay)],
            cwd=str(REPO)).returncode
        if diff:
            raise SystemExit(f"config diff check failed for {v['name']}")
        print(f"built {v['executable']} (config diff OK)")


def stage_survey(args):
    pairs = [("1C.fullBW.baseline", "baseline", t) for t in candidates()]
    run_many(args.jobs, pairs, CS)


def stage_select(_):
    parse = [sys.executable, str(REPO / "scripts/parse_stats.py"),
             str(RESULTS / "baseline"), "--output",
             str(REPO / "results/csv/survey.csv")]
    log(" ".join(parse)); subprocess.run(parse, check=True)
    sel = [sys.executable, str(REPO / "scripts/select_traces.py")]
    log(" ".join(sel)); subprocess.run(sel, check=True)


def stage_report(_):
    cmd = [sys.executable, str(REPO / "scripts/baseline_report.py")]
    log(" ".join(cmd)); subprocess.run(cmd, check=True)


def stage_tune(args):
    traces = [r["path"] for r in selected("train")]
    variants = ready(parse_grid(REPO / "configs/grid.yaml"))
    pairs = [(v["executable"], v["name"], t)
             for v in variants for t in traces]
    print(f"tuning: {len(variants)} variants x {len(traces)} train traces")
    run_many(args.jobs, pairs, CS)


def stage_freeze(_):
    raise SystemExit(
        "freeze is a manual, reviewable step: set frozen: true for the best "
        "variant per family in configs/grid.yaml, write the parameters in "
        "docs/prereg.md, commit, record the hash — then run the heldout stage.")


def stage_heldout(args):
    variants = ready(parse_grid(REPO / "configs/grid.yaml"), want_frozen=True)
    if not variants:
        raise SystemExit("no frozen variants in configs/grid.yaml — freeze first")
    traces = [r["path"] for r in selected("heldout")]
    pairs = [(v["executable"], v["name"], t) for v in variants for t in traces]
    print(f"held-out: {len(variants)} frozen x {len(traces)} traces")
    run_many(args.jobs, pairs, CS)


def stage_parse(_):
    cmd = [sys.executable, str(REPO / "scripts/parse_stats.py"), str(RESULTS),
           "--selected", str(REPO / "traces/selected.csv")]
    log(" ".join(cmd)); subprocess.run(cmd, check=True)


def stage_figures(_):
    cmd = [sys.executable, str(REPO / "scripts/make_figures.py"),
           str(REPO / "results/csv/metrics.csv")]
    log(" ".join(cmd)); subprocess.run(cmd, check=True)


STAGES = {"build": stage_build, "build-variant": stage_build_variant,
          "survey": stage_survey, "select": stage_select,
          "report": stage_report, "tune": stage_tune, "freeze": stage_freeze,
          "heldout": stage_heldout, "parse": stage_parse,
          "figures": stage_figures}


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("stage", choices=list(STAGES) + ["all"])
    p.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    p.add_argument("--traces-dir", type=Path, default=None)
    args = p.parse_args()
    global TRACES_DIR
    if args.traces_dir is not None:
        TRACES_DIR = args.traces_dir

    if args.stage == "all":
        for name in ("build", "survey", "select", "report", "tune",
                     "parse", "figures"):
            print(f"=== stage: {name} ===", flush=True)
            STAGES[name](args)
        return
    STAGES[args.stage](args)


if __name__ == "__main__":
    main()
