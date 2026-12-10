# L1I Instruction Prefetching on DPC-4 ChampSim

An empirical comparison of next-line, FDIP-style, and entangling-style instruction prefetchers on DPC-4 `gtrace_v2` traces using ChampSim.

> **Scope and interpretation:** This repository contains a six-trace pilot (three training and three held-out traces), not the planned 20-trace study. Its results are exploratory and should not be generalized to the full DPC-4 trace population. The FDIP and EIP implementations are documented ChampSim approximations, not reproductions of the published designs.

## Project overview

The project studies whether L1 instruction-cache (L1I) prefetching improves front-end performance relative to the DPC-4 `1C.fullBW` baseline, which has no L1I prefetcher and uses Berti at L1D and Pythia at L2.

### Research questions

1. How instruction-cache-miss intensive are the selected traces?
2. How do the implemented prefetchers compare in IPC speed-up, L1I MPKI, accuracy, coverage, and added state?
3. Do training-trace results persist on held-out traces?

This is an empirical comparison, not a new prefetching technique.

New to the project? Start with [the beginner's project guide](docs/project_guide.md), which explains the concepts, workflow, metrics, graphs, outputs, limitations, and common viva questions in plain language.

## Pilot results

The following table reports the frozen variant in each family. Speed-up is the geometric mean of per-trace IPC ratios. Confidence intervals are 95% trace-level bootstrap intervals; `n` is the number of traces in that split.

| Prefetcher | Training speed-up (95% CI), n=3 | Held-out speed-up (95% CI), n=3 | All-trace speed-up (95% CI), n=6 |
|---|---:|---:|---:|
| Next-line, distance 4 | 1.1414 (1.0730–1.2371) | 1.1716 (1.0902–1.2759) | 1.1564 (1.0851–1.2381) |
| FDIP-style, lookahead 4 / queue 32 | 1.1281 (1.0668–1.2123) | 1.1565 (1.0821–1.2496) | 1.1422 (1.0782–1.2158) |
| EIP-style, 64 sets / confidence 2 | 1.0020 (0.9976–1.0068) | 1.0032 (1.0013–1.0055) | 1.0026 (0.9996–1.0057) |

For baseline characterization, the selected traces have L1I MPKI ranging from 4.14 to 15.36, with a median of 5.99. In this small pilot, the frozen next-line and FDIP-style variants have higher geometric-mean IPC than baseline on the reported splits. The EIP-style result is close to baseline, and its all-trace interval includes 1.0. These data do not establish that one family is statistically better than another; the intervals overlap, and each split contains only three traces.

Source data and analysis:

- Per-run simulator JSON and console output: `results/raw/`
- Normalized per-run metrics: `results/csv/metrics.csv`
- Baseline survey: `results/csv/survey.csv`
- Geometric means and confidence intervals: `results/csv/geomean_ci.csv`
- Interactive, offline dashboard: `results/figures/experiment_dashboard.html`

Do not treat `tests/dummy_metrics.csv` as experimental data.

## Experimental method

- **Simulator:** CMU SAFARI ChampSim, pinned to commit `6513c5c45212ca677a9f046a51f278a70b0360f0`.
- **Baseline:** `dpc4/1C.fullBW.baseline.json`; L1I prefetching disabled, Berti at L1D, and Pythia at L2.
- **Run window:** 10 million warm-up instructions and 50 million simulation instructions.
- **Trace population:** DPC-4 `gtrace_v2`.
- **Pilot selection:** Six traces selected by manifest file size from a seeded candidate pool without using prefetcher performance. The traces were sorted by baseline L1I MPKI into three strata; one trace per stratum was assigned to training and one to held-out.
- **Variant selection:** One variant per family was frozen based on training-trace geometric-mean speed-up. Held-out traces were reserved for evaluation.
- **Storage target:** At most 32 KiB of added algorithmic state per prefetcher. Reported values are logical state estimates, not measured binary footprints.

The trace list, split, and selection protocol are in `traces/selected.csv` and `docs/prereg.md`. The selected trace files themselves are large external downloads and are not stored in Git.

### Metrics

- **IPC speed-up:** `IPC(prefetcher) / IPC(baseline)` per trace.
- **L1I MPKI:** `1,000 × L1I demand misses / retired instructions`.
- **Accuracy:** useful L1I prefetches / issued L1I prefetches.
- **Coverage:** `(baseline L1I misses − L1I misses with prefetcher) / baseline L1I misses`.
- **Storage:** declared bytes of added algorithmic state.

Confidence intervals are calculated over trace-level speed-ups. When NumPy is unavailable, `scripts/bootstrap.py` computes the exact nonparametric bootstrap distribution for samples of up to six traces; when NumPy is installed, it uses 10,000 seeded bootstrap resamples.

## Implemented prefetchers

| Family | Evaluated variants | Design summary and limitations |
|---|---|---|
| Next-line | Distances 1, 2, and 4 | Branch-triggered instruction-line prefetching. In the pinned ChampSim version, the implementation uses the branch callback rather than an instruction-cache-access callback. |
| FDIP-style | Lookahead 2 or 4; queue depth 16 or 32 | Builds a bounded queue of predicted-path blocks. It is not a decoupled fetch-target queue or a complete front-end fetch engine. |
| EIP-style | 64 or 128 sets; confidence threshold 2 | Learns branch-source/target correlations. It does not implement the papers' miss-latency and access-history correlations, so this is a material approximation. |

Implementation details and limitations:

- `docs/walkthrough_l1i_nextline.md`
- `docs/walkthrough_l1i_fdip.md`
- `docs/walkthrough_l1i_eip.md`
- `docs/storage_budget.md`

## Repository structure

```text
configs/                 Variant grid and ChampSim overlays
docs/                    Method, environment, walkthroughs, literature, report guidance
extern/ChampSim/         ChampSim Git submodule
logs/                    Build, run, and smoke-test logs
modules/prefetcher/      Project L1I prefetcher implementations and variants
results/raw/             Per-run ChampSim JSON and console output
results/csv/              Normalized metrics and statistical summaries
results/figures/          Dashboard and generated plots
scripts/                  Build, run, parse, validate, and analysis utilities
tests/                    Synthetic analysis input and targeted checks
traces/                   Trace selection, manifest, and URL lists; trace files are external
```

## Reproducing the project

### Requirements

- Ubuntu Linux or Ubuntu on WSL2. The recorded build environment is Ubuntu 24.04 on WSL2.
- Git with submodule support, Python 3, Bash, and a C++ build toolchain.
- ChampSim dependencies installed via its bundled vcpkg workflow.
- `pandas` and `matplotlib` for figure generation. NumPy is optional for the bootstrap script.

The build and run scripts are Bash/Python scripts; use a Linux or WSL shell, not native Windows PowerShell.

### Clone and build

```bash
git clone --recurse-submodules https://github.com/supreetvardhamane/champsim-instruction-prefetching.git
cd champsim-instruction-prefetching

git submodule update --init --recursive extern/ChampSim
bash scripts/build.sh
python3 scripts/run_all.py build-variant
```

The build script checks out the pinned ChampSim revision and builds the baseline. Variant builds apply overlays and validate configuration differences. See `docs/build_recipe.md` and `docs/env.md` for the recorded build details.

### Download selected traces

Trace files are large and must be obtained separately. Set `TRACES_DIR` to the directory where you want them stored, then use the selected-trace URL list:

```bash
export TRACES_DIR="$HOME/traces/dpc4"
bash scripts/download_traces.sh "$TRACES_DIR" traces/urls_selected.txt
```

The downloader verifies each trace's size against `traces/manifest.txt`. The run driver defaults to `~/traces/dpc4`; alternatively, pass `--traces-dir PATH`.

### Run the pilot stages

With the required binaries built and the selected traces downloaded:

```bash
python3 scripts/run_all.py tune
python3 scripts/run_all.py heldout
python3 scripts/run_all.py parse
python3 scripts/run_all.py figures
```

The training and freeze decisions are recorded in `configs/grid.yaml` and `docs/prereg.md`. Review these before running: do not use held-out results to tune or select variants. Existing raw JSON outputs are not overwritten; completed runs are skipped.

The `all` stage includes the candidate survey and trace selection. Reproducing that earlier full pipeline requires the candidate-pool traces listed in `traces/urls_candidates.txt`, not only the six selected pilot traces.

### Rebuild analysis from existing raw outputs

```bash
python3 scripts/parse_stats.py results/raw --selected traces/selected.csv
python3 scripts/bootstrap.py results/csv/metrics.csv
python3 scripts/make_figures.py results/csv/metrics.csv
```

To regenerate the declared storage accounting:

```bash
python3 scripts/storage_budget.py
```

The FDIP queue policy has a targeted test:

```bash
bash scripts/test_fdip_queue.sh
```

## Reproducibility and research integrity

- Keep the baseline configuration unchanged except for the L1I prefetcher selection; use the config-diff checker when building variants.
- Keep training and held-out traces separate. Do not select or tune variants using held-out results.
- Preserve raw simulator outputs and derive CSVs and figures from those outputs.
- Record commands in `logs/commands.log` and environment/build details in `docs/env.md`.
- Do not invent runs, metrics, hashes, citations, runtimes, student hours, or faculty approvals.
- Record unavailable or incomplete work in `docs/blockers.md`; distinguish verified results from limitations.
- The literature gap is provisional; use the cautious wording and search limitations in `docs/gap_statement.md`.
- Declare AI assistance in the final report.

## Course deliverables

The repository is project evidence, not a substitute for the course submission. The project guidance calls for an individual 4–6 page report and an 8-slide presentation, plus student-owned handwritten notes and a learning log. Follow the supplied assignment document for exact formatting, cover-page fields, and file naming. See `docs/report_assembly.md` for the report checklist and `docs/co_po_pso.md` for the proposed evidence map; faculty approval of that map is pending.

## License and references

See [LICENSE](LICENSE) for licensing terms. The literature verification aid and citation notes are in `docs/literature_table.md`; verify sources and cite the works used in the final report.
