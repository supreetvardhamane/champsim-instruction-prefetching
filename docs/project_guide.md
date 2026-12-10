# Project P07: a beginner's guide

This guide explains the project from the beginning: what problem it studies, what the simulator does, how to read the results, what files are produced, and how to answer common viva questions. It is an explanation of the repository, not a replacement for reading the code or the cited papers.

## 1. The project in one minute

A processor runs a program by fetching and executing machine instructions. The instructions it needs are stored in memory, but main memory is much slower than the processor. A small, fast instruction cache called the **L1 instruction cache (L1I)** keeps recently used instructions close to the processor.

When the next instruction is not in L1I, the processor has to wait for it to arrive. This is an **instruction-cache miss**. One way to reduce this waiting is to predict which instruction cache lines will be needed soon and request them early. This is called **instruction prefetching**.

This project uses ChampSim, a computer-architecture simulator, to compare three L1I prefetcher approaches on DPC-4 `gtrace_v2` program traces:

1. A simple next-line prefetcher.
2. An FDIP-style predicted-path queue.
3. An EIP-style branch source/target correlation table.

We compare each approach with a baseline that has no L1I prefetcher. We measure performance and cache behavior, and report the limitations of our implementations. The current experiment is a **six-trace pilot**: three training traces and three held-out traces. It is not the originally planned 20-trace study.

## 2. Important words in plain language

| Term | Simple meaning |
|---|---|
| **Trace** | A recorded stream of program activity that the simulator replays. It is an input workload, not the program source code. |
| **ChampSim** | A simulator that models processor and cache behavior while replaying traces. It lets us compare designs under the same simulated conditions. |
| **Cache line** | A fixed-size chunk moved between memory and cache. This project uses 64-byte lines in the pinned configuration. |
| **L1I** | Level-1 instruction cache: a small, fast cache for instructions. |
| **Prefetcher** | Hardware-like logic that predicts future memory requests and asks for data before the processor needs it. |
| **Demand miss** | A cache miss caused by an instruction request that the processor actually needs now, rather than a prefetch request. |
| **IPC** | Instructions per cycle; a higher value generally means more work completed per simulated cycle. |
| **MPKI** | Misses per thousand instructions. Lower L1I MPKI means fewer instruction-cache demand misses per unit of work. |
| **Accuracy** | Of the prefetch requests issued, what fraction were later useful. |
| **Coverage** | Of the baseline instruction-cache misses, what fraction were avoided with prefetching. |
| **Training traces** | The workloads used to compare parameter choices and select one variant from each family. |
| **Held-out traces** | Workloads kept aside until after variant selection, to check whether the selected variants also help on traces not used for tuning. |
| **Geometric mean** | A way to combine ratios such as per-trace speed-ups. It treats proportional changes symmetrically and is commonly used for performance ratios. |
| **Confidence interval (CI)** | A range that describes uncertainty in an estimate. A wide interval means the result is uncertain; a small trace sample tends to produce limited evidence. |

### A simple analogy for prefetching

Imagine walking through a library to collect books. The L1I cache is the small set of books on your desk. A cache miss happens when the book you need is not on the desk and you must walk to the shelves. A prefetcher tries to guess which book you will need next and brings it to the desk early. A good guess can save time; a wrong guess uses effort and space without helping.

## 3. What exactly are we comparing?

### Baseline

The baseline is the DPC-4 `1C.fullBW` ChampSim configuration with L1I prefetching disabled. It keeps the other configured components fixed, including Berti at L1D and Pythia at L2. Each prefetcher result is compared to the baseline on the **same trace**.

Keeping the rest of the configuration the same matters: if multiple things changed between runs, we would not know which change caused the performance difference.

### The three prefetcher families

#### Next-line

The next-line family asks for instruction cache lines after the line indicated by the predicted branch path. The variants use different prefetch distances: 1, 2, or 4 lines.

It is the simplest approach. It can work when instructions are laid out sequentially, but it can also fetch lines that are never used after a branch changes the execution path.

#### FDIP-style

The FDIP-style implementation uses a bounded first-in, first-out (FIFO) queue of instruction blocks inferred from the predicted path. It can look ahead by 2 or 4 lines and use queue depths of 16 or 32.

This is an approximation, not a complete reproduction of Fetch-Directed Instruction Prefetching. It does not implement a full decoupled front end or a full fetch-target queue. See `docs/walkthrough_l1i_fdip.md` for the queue policy and specific limitations.

#### EIP-style

The EIP-style implementation keeps a small table associating a branch source with predicted destination blocks. A confidence threshold prevents it from prefetching a destination until the association has been observed enough times. The variants use 64 or 128 table sets, four ways, and confidence threshold 2.

This is also an approximation, not a reproduction of the published Entangling Instruction Prefetcher. The pinned ChampSim callback does not expose the instruction-access and miss-latency history needed by the paper's design, so this project uses branch source/target correlations instead. This difference is important when explaining or interpreting the results.

## 4. How the experiment works

The overall process is:

```text
Choose traces before tuning
          |
          v
Run the baseline on each selected trace
          |
          v
Split selected traces into training and held-out groups
          |
          v
Build and run parameter variants on training traces
          |
          v
Choose one frozen variant per family using training results
          |
          v
Run only the frozen variants on held-out traces
          |
          v
Parse simulator JSON into CSV metrics
          |
          v
Calculate geomeans and confidence intervals; generate dashboard/plots
```

### Why have training and held-out traces?

If we choose a design after looking at every trace, then the final results are partly tailored to those same workloads. That can make the design appear more successful than it would be on new workloads.

Instead, we use training traces to choose parameter settings, freeze one variant per family, and then evaluate those frozen variants on held-out traces. Held-out results are an additional check, not a guarantee of general performance. There are only three held-out traces in this pilot, so conclusions remain limited.

### Why is this only a pilot?

The planned study called for 20 traces. The current preregistration documents a six-trace subset selected from a seeded candidate pool because of the storage budget. The six traces are divided into three baseline-MPKI strata, with one training and one held-out trace in each stratum.

This is a documented change in scope. It must not be described as a completed 20-trace study or used to make broad claims about all DPC-4 traces.

## 5. What do the measurements mean?

### IPC speed-up

For each trace:

```text
speed-up = IPC with prefetcher / IPC with baseline
```

- `1.0x` means the same IPC as the baseline.
- Greater than `1.0x` means higher IPC than baseline.
- Less than `1.0x` means lower IPC than baseline.

For example, `1.10x` means the measured IPC was about 10% higher than that trace's baseline IPC. This is a simulator result for that trace and setup; it is not automatically a 10% improvement on a physical processor or on all programs.

### L1I MPKI

```text
L1I MPKI = 1,000 × L1I demand misses / retired instructions
```

This normalizes demand misses by the number of instructions completed. Lower is generally better for this cache metric, but MPKI alone does not tell us the full performance result. For example, prefetch traffic and timing can affect whether fewer misses translate into higher IPC.

### Accuracy

```text
accuracy = useful L1I prefetches / issued L1I prefetches
```

Accuracy asks whether prefetches were useful. A high accuracy does not necessarily mean high coverage: a prefetcher can be accurate but issue very few requests.

### Coverage

```text
coverage = (baseline L1I misses − L1I misses with prefetcher)
           / baseline L1I misses
```

Coverage asks how much of the baseline's L1I miss count was avoided. A prefetcher can have high coverage but low accuracy if it issues many unnecessary requests.

Accuracy and coverage are different measures. Neither replaces IPC speed-up: IPC is the direct performance ratio used in this experiment.

### Confidence intervals and bootstrap

The project estimates uncertainty by resampling the trace-level speed-ups with replacement and recalculating the geometric mean. If NumPy is unavailable, `scripts/bootstrap.py` uses the exact resampling distribution for samples of up to six traces. If NumPy is installed, it instead uses 10,000 seeded bootstrap resamples. Record which environment was used when regenerating summaries, because those methods can produce slightly different interval bounds.

### Storage

Storage is an estimate of additional algorithmic state in each prefetcher. The project targets no more than 32 KiB per prefetcher. The accounting in `docs/storage_budget.md` counts logical fields and excludes compiler padding and common simulator/runtime objects; it is not a measured binary-size or physical-hardware measurement.

## 6. How to read the results dashboard

Open `results/figures/experiment_dashboard.html` in a browser. It is a self-contained offline dashboard, and its split selector changes the displayed records to training, held-out, or all selected traces.

### Summary cards

- **Runs in view:** number of non-baseline variant records currently shown. The dashboard also separately reports the number of parsed baseline/variant records.
- **Top geomean speed-up:** highest geometric-mean speed-up among the displayed variants for the selected split. It is a summary, not proof that this design is universally best.
- **Best L1I MPKI:** the lowest displayed L1I MPKI observation, associated with its trace and variant. Compare it with that trace's baseline; it is not an average across all workloads.
- **Held-out coverage:** the dashboard's `3/3` indicator refers to held-out workload/run availability, not the prefetching coverage formula defined above. Use the `coverage` column in `results/csv/metrics.csv` for the metric.

### Speed-up by workload

Each bar represents the IPC ratio for one trace and prefetcher. The vertical reference at `1.0x` is baseline parity:

- Bar to the right of `1.0x`: higher IPC than baseline for that trace.
- Bar to the left of `1.0x`: lower IPC than baseline for that trace.

Compare within a trace to see how variants differ on the same workload. Do not compare bars from different traces as if they were the same program; their baseline behavior can differ.

### L1I MPKI by workload

This panel shows demand misses per thousand instructions. Lower values mean fewer L1I demand misses for that trace and variant. The value is not a speed-up: check the speed-up panel as well to understand whether the change improved IPC.

### Geomean speed-up with 95% interval

Each point is a geometric-mean speed-up across the selected split; the horizontal line shows its 95% bootstrap interval. The dashed `1.0x` line means parity with baseline.

- If an interval is entirely above `1.0x`, the observed interval is consistent with a gain under this analysis.
- If it crosses `1.0x`, the pilot does not clearly distinguish the result from parity.
- If two variants' intervals overlap, do not claim that one is statistically better solely from their point estimates.

With only three traces in a split, intervals are based on very little workload diversity. They do not remove the need to discuss sample size and limitations.

## 7. Other graphs and generated files

The repository currently contains the HTML dashboard. The separate `scripts/make_figures.py` program can generate the following PNG plots from `results/csv/metrics.csv` when the required Python packages are installed:

| Output | What it shows | How to read it |
|---|---|---|
| `results/figures/speedup_by_trace.png` | Per-trace IPC speed-up by prefetcher | Compare each bar with `1.0`; above means faster IPC than that trace's baseline. |
| `results/figures/accuracy_coverage.png` | Accuracy on one axis and coverage on the other | Higher values on both axes are generally desirable, but also check speed-up and traffic. |
| `results/figures/l1i_mpki_before_after.png` | Mean baseline and prefetcher L1I MPKI grouped by prefetcher | Lower prefetcher MPKI suggests fewer demand misses; averages can hide trace-to-trace differences. |
| `results/figures/storage_speedup.png` | Storage bytes versus geomean speed-up | Generated only if the input data contains both `storage_bytes` and geomean columns. The current parser does not add `storage_bytes`, so use `docs/storage_budget.md` for the current storage estimates. |

The dashboard does not currently have a dedicated accuracy-versus-coverage plot; that scatter plot is produced by `make_figures.py` when run. Its presence in the output directory depends on running the figure-generation script.

To generate the PNGs:

```bash
python3 scripts/make_figures.py results/csv/metrics.csv
```

The figures are summaries. The CSV and per-trace raw JSON are needed to inspect exact values and trace-level variation.

## 8. What files does the project produce?

### Raw simulator output

Each completed simulation normally produces a JSON statistics file, plus standard output and error text, organized by prefetcher and trace under `results/raw/`. The JSON contains simulator counters such as instructions, cycles, cache misses, and prefetch statistics.

Raw data is the evidence from which analysis should be regenerated. Do not replace it with manually typed values or the synthetic data in `tests/dummy_metrics.csv`.

### Normalized metrics CSV

`results/csv/metrics.csv` is produced by `scripts/parse_stats.py`. It converts raw ChampSim statistics to one row per run, including fields such as:

- instructions, cycles, and IPC;
- L1I demand misses and MPKI;
- prefetches issued and useful prefetches;
- accuracy and coverage;
- trace name, prefetcher name, and source JSON path;
- training/held-out split and speed-up when baseline data is available.

If a baseline record for a trace is missing, speed-up and coverage cannot be calculated reliably for that trace.

### Baseline survey CSV

`results/csv/survey.csv` records parsed baseline measurements used to characterize and select traces.

### Geomean and confidence-interval CSV

`results/csv/geomean_ci.csv` contains one row per prefetcher and split, with the number of traces, geometric-mean speed-up, and 95% interval bounds. The fields are `prefetcher`, `split`, `n`, `geomean_speedup`, `ci95_low`, and `ci95_high`.

### Figures

`results/figures/experiment_dashboard.html` is the offline dashboard. PNG plots are optional outputs from `scripts/make_figures.py`; the script may create only the plots whose required columns exist.

### Logs and configuration evidence

- `logs/commands.log`: commands recorded by the run driver.
- `logs/`: build and smoke-test evidence.
- `configs/overlays/`: variant configuration changes relative to the baseline.
- `configs/grid.yaml`: variant names, parameters, readiness, and frozen selections.
- `traces/selected.csv`: trace paths and training/held-out assignments.
- `docs/prereg.md`: planned method, selection protocol, tuning choices, and freeze record.

## 9. Important data-completeness check

At the time this guide was prepared, a local inventory showed **21 JSON files under `results/raw/`**, while `results/csv/metrics.csv` contains **42 data rows**. The raw JSON inventory includes baseline, EIP, and next-line directories; there are no FDIP raw JSON files in that inventory, even though the metrics CSV and dashboard include FDIP results.

This difference means the checked-in raw files do not currently appear to be a complete one-to-one source for every row in the metrics CSV. Before claiming that all reported results can be reproduced from the raw files in this checkout, reconcile the raw-output folders with the CSV and dashboard source data. Do not silently assume missing files exist, and do not delete or overwrite results to make the counts match.

Useful checks before submission:

1. Confirm every `source` path in `results/csv/metrics.csv` points to an existing raw JSON file.
2. Confirm every raw JSON run expected by the frozen design appears in the metrics CSV.
3. Regenerate the metrics and confidence-interval CSVs from the available raw data in a separate review copy, then compare them with the committed summaries.
4. Record any missing source data or reproducibility limitation explicitly.

## 10. Reproducing the workflow

Use Ubuntu or WSL because the build and helper scripts use Bash. See `README.md`, `docs/build_recipe.md`, and `docs/env.md` for the full setup record.

```bash
# Build the pinned ChampSim baseline and project variants.
bash scripts/build.sh
python3 scripts/run_all.py build-variant

# Download the selected trace files outside the repository.
export TRACES_DIR="$HOME/traces/dpc4"
bash scripts/download_traces.sh "$TRACES_DIR" traces/urls_selected.txt

# Run training, then the already-frozen held-out variants.
python3 scripts/run_all.py tune
python3 scripts/run_all.py heldout

# Parse output and create analysis.
python3 scripts/run_all.py parse
python3 scripts/run_all.py figures
python3 scripts/make_dashboard.py
```

The held-out stage uses the variants marked as frozen in `configs/grid.yaml` (the current experiment freezes one per family). Never use held-out results to choose or retune variants. Existing JSON outputs are skipped by the run driver rather than overwritten.

To analyze only the raw data already available:

```bash
python3 scripts/parse_stats.py results/raw --selected traces/selected.csv
python3 scripts/bootstrap.py results/csv/metrics.csv
python3 scripts/make_dashboard.py
```

Run this in a copy or preserve the current CSVs first if you need to compare regenerated outputs with the existing summaries.

## 11. Viva questions and suggested answers

Use these as learning prompts. Explain in your own words and be ready to point to the source files and measurements.

### What problem are you solving?

We study instruction-cache misses that can stall instruction delivery. We test whether predicting and fetching instruction cache lines early can improve simulated performance on the selected DPC-4 traces.

### What is an instruction prefetcher?

It is logic that predicts which instruction cache lines may be needed soon and requests them before the processor needs them. A correct and timely prefetch can reduce waiting; a wrong prefetch can waste cache space or bandwidth.

### Why use ChampSim?

ChampSim provides a repeatable simulator environment for replaying traces and measuring processor/cache statistics. It lets us compare designs using the same baseline configuration and workloads. It is a simulation, not a measurement on physical hardware.

### Why do you use a baseline?

The baseline gives a reference for each trace. Comparing a prefetcher with its same-trace baseline helps isolate the effect of enabling that prefetcher while keeping the rest of the experiment fixed.

### What is the difference between MPKI, accuracy, coverage, and speed-up?

MPKI counts demand misses per thousand instructions. Accuracy is the fraction of issued prefetches that are useful. Coverage is the fraction of baseline misses avoided. Speed-up is the IPC ratio against baseline. They answer different questions, so we report more than one.

### Why separate training and held-out traces?

Training traces are used to choose parameters. Held-out traces are not used in that choice and provide a limited check on unseen workloads. This reduces tuning bias, but three held-out traces are too few to prove broad generalization.

### Why report a geometric mean?

Speed-up is a ratio. The geometric mean combines ratios in a way that treats reciprocal changes symmetrically and avoids letting a few high-IPC workloads dominate simply because of their scale.

### Does a speed-up above 1 prove the prefetcher is always better?

No. It means the measured geometric-mean IPC ratio for the stated traces and setup is above 1. Per-trace outcomes can differ, confidence intervals may cross 1, and this six-trace pilot cannot establish universal performance.

### Is this a reproduction of the published FDIP and EIP algorithms?

No. They are explicitly labelled approximations. The pinned ChampSim API exposes branch callbacks but not all instruction cache access and latency information used by those papers. The implementation details and deviations are documented in the walkthroughs.

### What is the main limitation?

The pilot has only six traces, with three in each split, rather than the planned 20. The results have limited workload diversity and should not be generalized to all DPC-4 traces. There is also a raw-output completeness discrepancy that must be reconciled before claiming full reproducibility from the checked-in raw files.

### What would you do next?

First reconcile the raw JSON with the metrics and dashboard. Then, subject to storage and runtime constraints, expand the pilot toward the preregistered trace count, preserve the training/held-out separation, validate all counters against the pinned ChampSim output, and report any method changes before interpreting results.

## 12. What not to claim

- Do not say this is the completed 20-trace study; it is a six-trace pilot.
- Do not claim FDIP or EIP was reproduced exactly; both are documented approximations.
- Do not say simulated speed-up is a guaranteed hardware speed-up.
- Do not say one approach is statistically superior when the evidence does not establish that.
- Do not present synthetic test data as measured results.
- Do not claim all result rows can be reproduced from the currently inventoried raw JSON until the mismatch described above is resolved.
- Do not invent missing trace runs, citations, student hours, or faculty approvals.

## Further reading in this repository

- `README.md`: concise project overview and reproduction entry point.
- `docs/prereg.md`: trace selection, metrics, tuning grid, and freeze record.
- `docs/walkthrough_l1i_nextline.md`: next-line callback and behavior.
- `docs/walkthrough_l1i_fdip.md`: queue behavior and FDIP-style limitations.
- `docs/walkthrough_l1i_eip.md`: table behavior and EIP-style limitations.
- `docs/storage_budget.md`: declared algorithmic state accounting.
- `docs/literature_table.md` and `docs/gap_statement.md`: source verification aid and cautious research-gap wording.
- `docs/report_assembly.md`: course report checklist.
