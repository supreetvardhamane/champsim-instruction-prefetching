# ABL2 · Project P07 — 3-Day MVP Implementation Plan

**Instruction prefetching on frontend-bound Google (gtrace_v2) traces — DPC-4 ChampSim** Student: Supreet Vardhamane · USN 1SI24CS179 · SIT Tumakuru · Course S5CSPE04 · Faculty: Dr. Kallinatha H D · 20 marks

> Give this file to the agent. It is the **minimum viable version**: only what the ABL2 rubric needs, sized for **3 days**. Everything else (environment grids, interaction study, extra sensitivity runs, long tuning) has been cut. Read sections 0–2 before running anything.

---

## 0. Rules (non-negotiable, kept because the rubric/viva depend on them)

1. **Never fabricate** numbers, logs, hashes, hours, plots or citations. If something cannot run, write `BLOCKED: <reason>` in `docs/blockers.md` and continue.
2. **Honest-research rules:** one fixed ChampSim commit (record it); trace list fixed *before* any prefetcher result; tune on **training** traces only, report **held-out** too; report **geometric-mean speed-up with 95 % bootstrap CI and n**; count **every byte** of added state; no oracle/future information; every claim has a source or a measurement.
3. **Baseline must stay unchanged** except the L1I prefetcher field (check with a config diff).
4. **AI use is declared** in the report; every module gets `docs/walkthrough_<module>.md` (line-by-line) so the student can explain it in the viva.
5. The agent never fakes **student-only items** (section 8).
6. Log commands to `logs/commands.log`; keep build/run logs in `logs/`.

---

## 1. Scope (MVP)

**Build** three L1I prefetchers in ChampSim — **next-line, FDIP-style, entangling-style (EIP-style)** — and compare them against the DPC-4 baseline (Berti at L1D, Pythia at L2, **no L1I prefetcher**, config `1C.fullBW`) on **20 `gtrace_v2` traces** (10 training / 10 held-out, stratified by L1I MPKI).

**Metrics:** IPC (speed-up), L1I MPKI, accuracy, coverage, storage bytes. **Questions:** (RQ1) how L1I-miss-bound are these traces? (RQ2) which prefetcher is best at a stated storage budget? (RQ3) do training results hold on held-out traces?

**Honest novelty statement (use this wording):** to our knowledge, not reported in the sources reviewed, these three prefetchers on DPC-4 `gtrace_v2` traces under a Berti+Pythia baseline. It is an empirical comparison, not a new technique; a negative/inconclusive result is acceptable if reported honestly. *Future work (not done):* interaction with data prefetchers, bandwidth sensitivity, hybrid prefetcher.

**Deliverables:** public GitHub repo (code, JSON configs, one-command script, raw CSVs, plots, LICENSE, README, tagged release) · typed report 4–6 pages · 8-slide deck · handwritten notes + learning log (student) · file names `S5CSPE04_ABL2_1SI24CS179_<Name>.pdf/.pptx`.

---

## 2. Facts already verified (8 Dec 2026) — and what was not

**Verified**

- ChampSim fork: `https://github.com/CMU-SAFARI/ChampSim`, HEAD seen `6513c5c45212ca677a9f046a51f278a70b0360f0` (15 Dec 2025). Default pin unless told otherwise.
- DPC-4 repo: `https://github.com/CMU-SAFARI/DPC4`, HEAD seen `051684493c8439312b9c4c3af38fa25100834afa` (24 Sep 2026). Scripts in `scripts/` (`create_jobs.py`, `eval.xlsx`, `dpc.1c.csv` …).
- Baseline config `dpc4/1C.fullBW.baseline.json`: L1I 128×8 (64 KB), `pq_size 32`, `mshr_size 8`, `virtual_prefetch true`, **`prefetcher "no"`**; L1D Berti; L2C Pythia; LLC DRRIP; `ifetch_buffer_size 64`; perceptron branch predictor; DRAM 4800 MT/s.
- **L1I prefetcher hook exists.** Module hooks: `prefetcher_initialize`, `prefetcher_cache_operate(addr, ip, cache_hit, useful_prefetch, type, metadata_in)`, `prefetcher_cache_fill(...)`, `prefetcher_branch_operate(ip, branch_type, branch_target)` (called from `O3_CPU::do_predict_branch`, src/ooo_cpu.cc ≈ line 166, when the branch predictor is used), `prefetcher_cycle_operate`, `prefetcher_final_stats`. Prefetch call: `prefetch_line(champsim::address{...}, true, metadata_in)`.
- **Front end:** branch prediction runs as instructions enter the 64-entry `IFETCH_BUFFER`, i.e. ahead of L1I fetch, so a `branch_operate`-driven prefetcher is already fetch-directed with a run-ahead window bounded by that buffer. No deeper decoupled FTQ was found — re-read `src/ooo_cpu.cc` and note it in `docs/frontend_notes.md`.
- Traces: `https://traces.rbera.com/dpc4/` (index `manifest.txt`: path, size, last-modified, checksum). `gtrace_v2` = 359 traces; whole set ≈ 1.5 TB — **never download all**.

**Not verified — do not assume**

- **No simulation was run; there are no results.** The trace host did not resolve from the planning sandbox. Run on a machine that can reach it (`curl -I https://traces.rbera.com/dpc4/manifest.txt` must return 200, else `BLOCKED`).
- A build using Ubuntu apt libraries **failed** (`module_decl.inc` not generated; empty `-isystem`). Use the **vcpkg route** below.
- The official warm-up/simulation window and the commit used for official scoring were not read (see D2).
- Papers not found in the Consensus corpus: Reinman et al. MICRO 1999, Ayers et al. AsmDB ISCA 2019, Brunner et al. MICRO 2024 — **verify DOIs yourself**; not evidence they are fake.

---

## 3. Repo layout (keep small)

```
abl2-p07/
├── README.md  LICENSE(Apache-2.0)  run_all.sh      # run_all.sh = ONE command: build→run→parse→plots
├── extern/ChampSim/        # git submodule pinned to recorded commit
├── modules/prefetcher/     # OUR modules: l1i_nextline*, l1i_fdip*, l1i_eip*  (variant dirs generated)
├── configs/  overlays/*.json  grid.yaml
├── traces/  selected.csv  urls_selected.txt
├── scripts/ gen_variants.py run_all.py parse_stats.py storage_budget.py bootstrap.py make_figures.py
├── results/ raw/ csv/ figures/
├── docs/    prereg.md frontend_notes.md storage_budget.md walkthrough_*.md literature_table.md gap_statement.md learning_log_TEMPLATE.md blockers.md
├── logs/    report/    slides/
```

---

## 4. Procedure (MVP phases)

### Phase 1 — Build ChampSim, lock the commit (≈ 2–3 h)

```bash
git submodule add https://github.com/CMU-SAFARI/ChampSim extern/ChampSim
cd extern/ChampSim && git checkout 6513c5c45212ca677a9f046a51f278a70b0360f0
git submodule update --init && vcpkg/bootstrap-vcpkg.sh && vcpkg/vcpkg install
./config.sh dpc4/1C.fullBW.baseline.json && make -j$(nproc)     # → bin/1C.fullBW.baseline
bin/1C.fullBW.baseline --help                                    # record real flag names
```

Record in `docs/env.md`: ChampSim + DPC4 `git rev-parse HEAD`, compiler, OS, `nproc`, date. Save build log. **Check:** binary builds; after Phase 2 download of one trace, a **1 M-instruction smoke run** finishes cleanly (`logs/smoke_baseline.txt`).

### Phase 2 — Traces: seeded survey, stratify, split (≈ 2 h + download/run time)

1. `curl -sO https://traces.rbera.com/dpc4/manifest.txt`; keep `gtrace_v2` rows (expect 359; report if different); print sizes and compare with free disk.
2. **Candidate pool:** `random.seed(20261208)`, draw **40** distinct gtrace_v2 traces → `traces/candidates.txt` (no IPC looked at). Download with `wget -x -nH -c -i urls.txt`; check sizes against the manifest.
3. **Survey = baseline runs.** Run `1C.fullBW.baseline` on all 40 with the **study window** (default **10 M warm-up + 50 M simulation**; confirm flags with `--help`). Record IPC and **L1I MPKI = 1000 × L1I demand misses / retired instructions**. These runs double as the baseline results — no rerun later.
4. **Select:** sort by MPKI → 4 quartile strata → `random.seed(20261209)` pick **5 per stratum = 20**; within each stratum **\~half train / half held-out** (10/10). Write `traces/selected.csv` (name, path, MPKI, stratum, split). Selection never uses prefetcher results; delete unused traces if disk is tight.
5. **Pre-register (`docs/prereg.md`, then `git commit` — record the hash):** commits, seeds, trace list/split, window, metric definitions (below), tuning grid, stats method, storage cap. **No tuning before this commit.**

**Metric definitions:** speed-up = IPC(pf)/IPC(baseline) per trace; accuracy = useful / issued L1I prefetches (ChampSim stats: `pf_issued`, `pf_useful`, `pf_useless`, `pf_fill` in `inc/cache_stats.h`; if a counter is missing, count it inside your module and print it in `prefetcher_final_stats` — do not patch the core); coverage = (baseline L1I misses − misses with pf) / baseline L1I misses.

### Phase 3 — Baseline evidence (≈ 1 h; run in background)

- Baseline outputs for the 20 selected traces already exist from the survey; copy to `results/raw/baseline/`.
- **Determinism check:** run one trace twice; outputs identical.
- Plot `fig_baseline_mpki_ipc.png` (per-trace baseline IPC and L1I MPKI, coloured by stratum).
- *Best effort, cap 30 min:* compare baseline IPC with `DPC4/scripts/eval.xlsx` if per-trace baseline IPC is there; otherwise state "no published per-trace reference located for these traces".
- Write `docs/baseline_report.md`: commit hashes, `sha256sum` of the config JSON, trace list, window, run command, outputs path.

### Phase 4 — Implement the three prefetchers (≈ 6–7 h)

Modules live in `modules/prefetcher/<name>/` and are enabled with an overlay JSON joined to the baseline (`./config.sh --no-compile-all-modules --module-dir <path>/modules configs/overlays/<x>.json dpc4/1C.fullBW.baseline.json`). ChampSim's `config.sh` reverses positional JSON arguments internally, so pass the overlay first to apply it over the baseline; compile only the selected module to avoid building unrelated modules:

```json
{ "executable_name": "1C.fullBW.l1i_nextline_d2", "L1I": { "prefetcher": "l1i_nextline_d2" } }
```

Class name = directory name; parameters are compile-time constants, so `scripts/gen_variants.py` generates one directory per variant. **Config diff vs baseline must show only `executable_name` and `L1I.prefetcher`.** You may read open-source IPC-1/ChampSim implementations for orientation — cite them, check licences, do not copy blindly.

**4.1 `l1i_nextline`** — on an L1I access to block B, prefetch B+1…B+d. Grid: d ∈ {1, 2, 4}. State ≈ 0 B.

**4.2 `l1i_fdip` (FDIP-style)** — driven by `prefetcher_branch_operate`: on a predicted-taken branch enqueue the target block and the next L−1 sequential blocks into a small queue; for fall-through enqueue the next block; issue from the queue in `prefetcher_cycle_operate` respecting `pq_size`/MSHR; a small recent-block filter avoids duplicates. Grid: L ∈ {2, 4} × queue depth ∈ {16, 32} (≤ 4 points). *Caveat for the report:* an FDIP-style approximation inside ChampSim's existing front end, not a full decoupled-FTQ core.

**4.3 `l1i_eip` (entangling-style)** — read Ros & Jimborean (CAL 2020, ISCA 2021) and Kalbande et al. (CAL 2026) first; implement a **simplified but mechanism-faithful** version and list every deviation in the walkthrough: a short **history buffer** of recently accessed blocks with timestamps; on an L1I miss/late prefetch for block D, measure its latency, pick a **source** block accessed at least that long ago, **entangle** source→D in a set-associative table (tag + 1–2 destinations + small confidence counter); on access to a source, prefetch its destinations. Grid: 2 table sizes (e.g., 64 vs 128 sets × 4 ways) × 1–2 confidence settings. No oracle information; count every bit.

**4.4 Storage (`scripts/storage_budget.py` → `docs/storage_budget.md`)** — bytes per structure (entries × bits). Cap: **≤ 32 KB** per prefetcher (assumption — confirm, D3).

**Check:** each module compiles, runs 1 M instructions on one trace, fits the cap, and on 2–3 training traces **reduces L1I MPKI** vs baseline (if not, debug before tuning — typical bug: virtual vs physical block numbers).

### Phase 5 — Tune on train, freeze, run held-out (≈ 3 h human, machine time extra)

1. **Time first:** measure one run's wall-time and estimate total runs. Total ≈ survey 40 + tuning (≈ 9 variants × 10 train traces = 90) + final (3 frozen × 10 held-out = 30) ≈ **160 runs**. If too slow, apply the cut ladder (section 6) and record it in `prereg.md` before running.
2. Run the grid on the **10 training traces**; pick **one best variant per family** by training geomean speed-up (keep all grid results).
3. **Freeze:** write the chosen parameters in `docs/prereg.md`, commit, record hash.
4. Run the 3 frozen prefetchers on the **10 held-out traces** (train results already exist from tuning). `run_all.py` must be idempotent, parallel, and never overwrite raw outputs; raw stdout compressed under `results/raw/`.

### Phase 6 — Analysis (≈ 2 h)

`scripts/bootstrap.py`:

```python
import numpy as np
rng = np.random.default_rng(20261210)
def gmean(x): return float(np.exp(np.mean(np.log(x))))
def boot_ci(s, n_boot=10_000):
    x = np.asarray(s, float); n = len(x)
    g = [gmean(x[rng.integers(0, n, n)]) for _ in range(n_boot)]
    return gmean(x), float(np.percentile(g, 2.5)), float(np.percentile(g, 97.5))
```

Report per prefetcher: geomean speed-up ± 95 % CI and n for **train, held-out, all** (strata only descriptively — n is tiny). Claim a gain only if the CI lower bound > 1.0. Figures (each from CSV via `make_figures.py`, caption states traces and n): per-trace speed-up bars; accuracy-vs-coverage scatter; L1I MPKI before/after; storage vs speed-up. Write `docs/analysis_note.md` including any negative result.

### Phase 7 — Literature, gap, report, slides, repo (≈ 6 h; start literature on Day 1 in parallel)

- **Literature table** (`docs/literature_table.md`): ≥ 6 papers from the sheet + a few labelled *additional* (Appendix A); verify each DOI (Crossref or publisher page) and log the date; mark unverified ones honestly.
- **Gap statement** (`docs/gap_statement.md`): the confirmed finding is that the Consensus search found no paper evaluating these three prefetchers on DPC-4 gtrace_v2 under a Berti+Pythia baseline. Before claiming it, do a quick targeted search (Google Scholar/arXiv, `DPC4/final-versions/`, DPC-4 slides) and state what was searched and when; if a published result exists, rephrase the question instead of claiming a gap.
- **Report (4–6 pages, Times New Roman 12 pt, single spacing, numbered headings/figures/tables, page numbers):** Abstract (150 words) · Introduction · Related work · Method (tools, commit hash, config, trace rule, storage) · Results (baseline characterisation; comparison with train vs held-out CIs) · Discussion (what worked/not; threats) · Conclusion/future work · References · **AI-assistance declaration**. Assembly order: front page (marks/evaluator fields blank) → contents → intro/plan → literature + gap → handwritten notes scans → method → results → discussion → GitHub link/README/commands → learning log + CO-PO-PSO → PPT handout/checklist.
- **Threats to validity (short):** FDIP-style approximation; ChampSim ≠ hardware; EIP porting pitfalls; 20-trace pilot (wide CIs); short 10M/50M window; one baseline commit; small tuning grid; no wrong-path analysis.
- **Slides (8):** problem · gap · method · setup (config/traces/split) · baseline evidence · main result (held-out CIs) · analysis + limits · conclusion/future work.
- **CO-PO-PSO (minimal):** CO2/CO3 · PO1, PO2, PO3, PO4, PO5 = 3; PO10, PO11 = 2; PSO1 = 3 (proposed in the ABL2 document; faculty approval pending) — fill "evidence reference" with real page/figure/file.
- **Repo:** `run_all.sh` reproduces from a fresh clone (test it once, save `logs/reproduce_test.log`); commit raw CSVs; README maps each figure/table to its command; tag `v1.0-submitted`.

---

## 5. 3-day schedule (≈ 8 h/day; machine time not counted)

| Day | Student/agent work | Background machine work |
| --- | --- | --- |
| **1** | Phase 1 build · Phase 2 manifest, pool, download, survey, selection, prereg commit · start **handwritten notes** (3 pages) | survey/baseline runs on 40 traces |
| **2** | Phase 4 implement + sanity-check 3 prefetchers · Phase 5 tuning on train, freeze, held-out runs · finish notes + gap page | tuning grid, then held-out runs |
| **3** | Phase 6 analysis/plots · Phase 7 report, slides, README, fresh-clone test, release tag · learning log, checklist | final reruns only if a run failed |

Ask the student for the exact submission time (D1) and back-plan from it. The learning log must show **real** hours; if the true total is below 24 h, log the true total — do not pad.

---

## 6. Cut ladder if time or compute runs short (in this order)

1. Drop the tuning grid to ≤ 5 variants total (next-line d ∈ {1,2}; FDIP 2 points; EIP 1 point).
2. Reduce to 16 traces (4 per stratum, 8/8) — record in `prereg.md` before running.
3. Shorten the window to 5 M / 25 M (declare as a limitation; confirm with faculty).
4. Never remove traces after seeing results; never skip the held-out run or the CIs.

---

## 7. Final self-check (agent, before handing to the student)

- [ ] `prereg.md` committed **before** tuning; freeze commit before held-out runs.
- [ ] Config diff shows only `executable_name` and `L1I.prefetcher`; determinism check passed.
- [ ] Held-out numbers from frozen parameters; tables/figures state n and CI.
- [ ] Storage table produced by script; each module has a walkthrough file matching the code.
- [ ] Report is 4–6 pages with 150-word abstract and AI declaration; no unverified citation.
- [ ] `run_all.sh` passes from a fresh clone; release tag exists.

## 8. Student-only items (agent prepares templates, never fakes)

Handwritten notes (≥ 3 pages on papers/tools + 1 page gap statement, own words) · signed learning log with real dates/hours · reading enough of the papers to explain them · front-page marks/evaluator/faculty fields left blank · viva: explain every line of code, every number, and a what-if (e.g., "L1I 32 KB instead of 64 KB?") · AI-assistance declaration confirmation.

## 9. Open decisions (ask; defaults in brackets)

- **D6** whether one shared team report is accepted or each student submits their own \[ask the faculty; default: each writes own report text\] · **D1** exact deadline \[\~3 days from 8 Dec 2026 — confirm\] · **D2** official warm-up/simulation window \[read `DPC4/scripts/create_jobs.py`/infrastructure page; else 10 M/50 M, declared\] · **D3** L1I prefetcher storage cap \[≤ 32 KB\] · **D4** file-name `<Name>` spelling \[SupreetVardhamane\] · **D5** where to run simulations \[measure throughput first\].

---

## 10. Team split (4 teammates: **A, B, C, D**)

**Team status:** a team of four is **permitted** (confirmed by the student; keep the faculty's permission message or a note of it in `docs/team.md`). The ABL2 document still requires teams to **split roles and declare them**, and says notes, code changes, slides and the learning log are each student's own work and are checked by re-running scripts or a live viva. So: declare the four roles on the front page and in the report, and keep the individual items below.

**Principle:** the *shared engineering* is divided four ways; the *individual* items (notes, log, report text, viva readiness) stay with each student. Teammate A is given work that needs little CPU: nothing in A's role requires running simulations except a 1 M-instruction smoke test.

| Role | Teammate | Engineering ownership (approx. hours) | Heavy compute? |
| --- | --- | --- | --- |
| **A — Literature, analysis & docs lead** | Teammate A | Next-line module (≈ 20 lines) + its walkthrough (2 h) · `storage_budget.py` (1.5 h) · `bootstrap.py`, `parse_stats.py`, `make_figures.py` (develop on a tiny **clearly-labelled dummy CSV** kept in `tests/`, never in `results/`) (5 h) · literature table + DOI verification + gap statement (4 h) · README / report assembly / CO-PO-PSO (2 h) | **No** (only a 1 M smoke run) |
| **B — Build, traces & baseline lead** | Tejesh C | ChampSim vcpkg build + pinned commit + `docs/env.md` + a **shared build recipe** (3 h) · manifest, seeded candidate draw, download, `selected.csv`, prereg commit (2.5 h) · `run_all.py` / `run_all.sh` + config-diff checker (3 h) · determinism and **cross-machine** check, baseline report, baseline plot (2.5 h) | **Yes** (builds, survey share, baseline runs) |
| **C — Entangling-style (EIP) lead** | Teammate C | `l1i_eip` module + variants + walkthrough (8 h) · sanity check on 2–3 training traces (1 h) · its tuning grid and held-out runs (2 h human) | **Yes** (its grid and held-out runs) |
| **D — FDIP-style lead** | Teammate D | `l1i_fdip` module + variants + walkthrough (6 h) · `frontend_notes.md` (re-read `ooo_cpu.cc`) (1.5 h) · sanity check (1 h) · its tuning grid and held-out runs (2 h human) | **Yes** (its grid and held-out runs) |

Balanced to ≈ 12 h of engineering per person; the other ≈ 12 h per person is the individual work below, giving the 24 h each student logs.

**Who runs what (machine time)**

- **Survey (40 baseline runs):** split the 40 candidate traces into three groups; **B, C and D** each run one group with the **same binary and window**; they exchange the result files; A merges the CSVs and sees the MPKI table (A does not run simulations).
- **Tuning:** each implementer (A's next-line grid runs on B's machine or are shared out by B; C runs EIP; D runs FDIP) runs their own variants on the **10 training traces** on their own laptop.
- **Held-out:** after the freeze commit, each implementer runs their own frozen prefetcher on the **10 held-out traces**; A's next-line is run by B or D. Raw outputs are sent to a shared folder with checksums.
- The baseline binary, window and config must be identical everywhere: same commit, same OS image/g++ version (use the same Ubuntu or WSL image), same flags. **Cross-machine determinism check (B owns it):** run one trace on two different laptops; the output files must be identical before any machine's results are mixed. If they differ, stop and fix the toolchain.
- Disk: every runner needs the traces it simulates. Share the 20 selected traces by cloud drive/USB (verify sizes/checksums against the manifest); the 40-trace survey is split so no laptop downloads all 40 unless it has disk.

**Individual items (every student, own words — not assigned to one person)**

1. Read all six sheet papers (or at least enough to explain them) and write the own **handwritten notes** (≥ 3 pages + 1 page gap statement).
2. Own **24-hour learning log** with real dates/hours and own signature.
3. Own **typed report** (4–6 pages) and own slides, unless the faculty accepts a shared team report (D6). Write results from the shared CSVs, but in your own words; declare AI assistance.
4. **Viva readiness:** each person must be able to explain the whole pipeline and the numbers, not only their own module. Run a 30-minute internal mock viva on Day 3 where each person explains another person's module.

**Git and credit:** one public repo; each person works on their own branch and merges by pull request; commits are made under each person's **own** name/account so the history shows who did what. Do not commit another person's work under your name. Put a `CONTRIBUTIONS.md` with role, files and approximate hours per person (must match the learning logs).

**Sync points (3 days)**

- **Day 1 morning:** B shares the build recipe and commit hash; everyone builds and runs the smoke test; B runs the cross-machine determinism check.
- **Day 1 evening:** survey results merged by A; B publishes `selected.csv` and the prereg commit. No tuning before that commit.
- **Day 2 midday:** C and D finish modules and sanity checks; B and A review config diffs and storage tables. **Day 2 evening:** tuning done, freeze commit, held-out runs start.
- **Day 3 morning:** raw results merged; A runs analysis; **Day 3 afternoon:** reports/slides, fresh-clone test of `run_all.sh` on a different laptop than B's, mock viva, final checklist.

**Fallbacks:** if C's EIP is not working by Day 2 noon, C ships a simpler faithful version and lists the deviations (do not delay the freeze); if one of B/C/D's machines fails, redistribute its runs among the other two; A's tasks never depend on running simulations.

---

## Appendix A — Literature seed (Consensus, 8 Dec 2026; claims "as reported" — read papers before citing numbers)

Consensus thread: [https://consensus.app/search/i-am-a-v-semester-cs-undergraduate-doing-a-compute/z6a62POjQW24udaGx2i9Yw/](https://consensus.app/search/i-am-a-v-semester-cs-undergraduate-doing-a-compute/z6a62POjQW24udaGx2i9Yw/)

**Sheet papers found:** (1) Ros & Jimborean, *A Cost-Effective Entangling Prefetcher for Instructions*, ISCA 2021, DOI 10.1109/isca52012.2021.00017 (up to 23 % gain at 40 KB). (2) Ros & Jimborean, *The Entangling Instruction Prefetcher*, IEEE CAL 2020, DOI 10.1109/lca.2020.3002947 (reports 29.3 % speed-up, 94.9 % coverage, 77.4 % accuracy; IPC-1 winner version). (3) Kalbande et al., *Untangling the Low Accuracy of the Entangling Instruction Prefetcher*, IEEE CAL 2026, DOI 10.1109/lca.2026.3676273 (earlier \~72–91 % accuracy vs gem5 re-evaluations \~44 %; read before implementing 4.3). **Sheet papers not found — verify yourself:** Reinman, Calder & Austin, *Fetch directed instruction prefetching*, MICRO 1999 (10.1109/MICRO.1999.809439); Ayers et al., *AsmDB*, ISCA 2019 (10.1145/3307650.3322234); Brunner et al., *Weeding out Front-End Stalls with Uneven Block Size Instruction Cache*, MICRO 2024 (10.1109/micro61859.2024.00102). **Additional (label "additional"):** Ishii et al., *Re-establishing FDIP: An Industry Perspective*, ISPASS 2021, 10.1109/ispass51385.2021.00034 · Asheim, Kumar, Grot, *FDIP Revisited*, arXiv 2006.13547 · Godala et al., *PDIP*, ASPLOS 2024, 10.1145/3620665.3640394 · Chacon et al., *Composite Instruction Prefetching*, ICCD 2022, 10.1109/iccd56317.2022.00076 · Hassan, Park, Black-Schaffer, *Second-level Caches: Not for Instructions*, ACM TACO 2025, 10.1145/3769080 (simulators lacking realistic FDIP can mis-state instruction-latency sensitivity) · Gober et al., *The Championship Simulator*, arXiv 2210.14324 (the citation the ChampSim README requests; not verified in the corpus). **Gap as far as searched:** no retrieved paper evaluates next-line/FDIP/entangling-style prefetchers on DPC-4 gtrace_v2 under a Berti+Pythia baseline — not proof of absence.

---

## Agent progress notes — Teammate A (updated 8 Dec 2026)

### Completed in the local workspace

- Created `/home/supreet/abl2-p07/` as the project workspace because no P07 repository existed in the workspace.
- Added the `l1i_nextline` source skeleton, d=1/2/4 config overlays, and `docs/walkthrough_l1i_nextline.md`.
- Added `scripts/storage_budget.py` and a next-line-only `docs/storage_budget.md`. FDIP/EIP totals are explicitly pending their implementations and bit layouts.
- Added `scripts/parse_stats.py`, `scripts/bootstrap.py`, and `scripts/make_figures.py`; added `tests/dummy_metrics.csv`, labeled synthetic and excluded from results.
- Added literature DOI verification notes, a provisional gap statement, README, Apache-2.0 license file, report assembly checklist, CO-PO-PSO evidence template, blocker list, and command log.
- Checked several DOI/publisher records by web search. Kalbande et al. (CAL 2026) is recorded with its IEEE document page. The targeted Google Scholar/arXiv and DPC4 materials gap search is pending.

### Not yet verified or complete

- At Teammate A's handoff, the next-line module was not compiled. Teammate C later verified the pinned module API, converted the project modules to native classes, and compiled all ready next-line variants; the 64-byte line size was confirmed in the baseline configuration.
- At Teammate A's handoff, no traces or ChampSim output were present. Since then, the first pilot trace and baseline/EIP smoke JSONs were added under `traces/downloaded/` and `logs/smoke/`; `parse_stats.py` field aliases remain unvalidated on full study output, and no findings or figures are claimed.
- Final report results/tables/plots and evidence page references await authentic shared results. Individual handwritten notes, learning log, reading, and viva preparation remain student-owned.
- At Teammate A's handoff, storage accounting covered next-line only. Teammate C has since added source-based estimates for both EIP variants; FDIP is still pending, so the project-wide budget remains incomplete.

### GitHub handoff status

- Published to the public repository [supreetvardhamane/champsim-instruction-prefetching](https://github.com/supreetvardhamane/champsim-instruction-prefetching) on branch `teammate-a`, commit `e2bf0502c09c99f73d44c3bcd85aa52556315a3f`. Pull request [#1](https://github.com/supreetvardhamane/champsim-instruction-prefetching/pull/1) was merged into `main` on 8 Dec 2026; merge commit `a3ce5c85588770e83d1ef7c0a622262d40442200`.

---

## Agent progress notes — Tejesh C (Teammate B, updated 8 Dec 2026)

### Completed in the local workspace

- Implemented the full Tejesh C (Teammate B) ownership (plan section 10, role B) as code and docs only — nothing was downloaded and no simulation was run, per the workspace constraint.
- Pinned the ChampSim submodule at commit `6513c5c45212ca677a9f046a51f278a70b0360f0` and wrote the shared build recipe: `docs/build_recipe.md`, `scripts/build.sh` (vcpkg route, baseline `config.sh` + `make`, `--help` smoke step), `docs/env.md` with fill-in fields for the first real build.
- Trace pipeline: fixed `scripts/draw_candidates.py` (removed a non-preregistered 2.1 GiB pool cut that had left only 6 candidates; seeded draw of 40 over all 359 `gtrace_v2` traces, seed 20261208) → `traces/candidates.txt` + `traces/urls_candidates.txt`; `scripts/download_traces.sh` now accepts a URL-file argument; `scripts/select_traces.py` (MPKI quartile strata, seed 20261209, 5 per stratum, 10/10 train/held-out split → `traces/selected.csv` + `traces/urls_selected.txt`).
- One-command driver: `scripts/run_all.py` (stages build, build-variant, survey, select, report, tune, freeze [manual by design], heldout, parse, figures) plus `run_all.sh`. Idempotent (skips a run whose output JSON exists, never overwrites raw outputs), parallel via `--jobs`, logs every command to `logs/commands.log`, refuses held-out runs until variants are frozen in `configs/grid.yaml`.
- Variant machinery at Teammate B's handoff: `scripts/gen_variants.py` + `configs/grid.yaml` generated next-line directories; FDIP/EIP entries were placeholders then. Teammate C has since added and generated the two EIP variants; FDIP remains pending Teammate D.
- Checkers: `scripts/check_config_diff.py` (only `executable_name` and `L1I.prefetcher` may differ from the baseline) and `scripts/check_determinism.py` (single-machine and cross-machine byte-identical output check, B owns it per the plan).
- Baseline evidence: `scripts/baseline_report.py` generates `docs/baseline_report.md` and `results/figures/fig_baseline_mpki_ipc.png` from the survey CSV; degrades to a PENDING note when matplotlib is absent.
- Docs: `docs/prereg.md` (pre-registration: pins, seeds, window, metrics, tuning grid, cut ladder, statistics, storage cap), `docs/team.md`, `CONTRIBUTIONS.md`, and an updated `docs/blockers.md`.
- Tested locally with dummy data in a temp directory (never in `results/`): all scripts compile; selection produces exactly 20 traces with a 10/10 split; the determinism checker passes on identical files and fails on a modified one; the config-diff checker accepts an allowed overlay diff and rejects an `L1I.mshr_size` change. Bugs found and fixed during testing: quartile slicing, dict hashing in the split draw, a basename-vs-manifest-path trace-name mismatch, and a `global` ordering error.

### Not yet verified or complete

- **At Teammate B's handoff:** ChampSim had not been built and no traces/survey were present. Teammate C later built the baseline and all five ready variants, confirmed CLI flags, and ran baseline/EIP smoke checks on the first trace.
- **Still pending:** only one of six pilot traces has been fully downloaded, and no full-window survey or baseline study run has completed. `traces/selected.csv`, `docs/baseline_report.md`, figures, and experimental findings remain pending.
- **PENDING at Teammate B's handoff:** teammates C (`l1i_eip`) and D (`l1i_fdip`) modules, variants, overlays and walkthroughs. Teammate C's implementation has since landed in the shared workspace; Teammate D's FDIP work remains pending.
- **PENDING:** open decisions D1–D6 (window, storage cap, deadline, report mode) and the DPC-4 `eval.xlsx` baseline comparison (30-minute best-effort cap).

### GitHub handoff status

- Published to the public repository [supreetvardhamane/champsim-instruction-prefetching](https://github.com/supreetvardhamane/champsim-instruction-prefetching) on branch `teammate-b`.
- Prereg commit (adds `docs/prereg.md`, before any tuning): `260dd6912c5bb343add296aeea45858cb11ae3fb` on `teammate-b`; follow-up record commit `c695ab4791a544b6885fcf734a1573eca7782175`; branch pushed to `origin/teammate-b` on 8 Dec 2026, pull request to be opened from `teammate-b` into `main`.

---

## Agent progress notes — Teammate C (updated 9 Dec 2026)

### Implemented in the local workspace

- Added `modules/prefetcher/l1i_eip/l1i_eip.cc`: bounded access history and pending-miss tables, cycle-tick latency estimate, set-associative source→destination links, two destinations per source, and confidence-gated prefetching. It uses only past observed accesses and has no trace/oracle lookahead.
- Added the 64-set and 128-set confidence-2 variants to `configs/grid.yaml`; generated their module directories with `scripts/gen_variants.py`; added matching overlay JSON files.
- Added `docs/walkthrough_l1i_eip.md` documenting the code path, simplifications, assumptions, and required API checks.
- Added `scripts/fix_cpu_cache_bindings.py`: at the pinned ChampSim revision, generated cache construction reverses the DPC-4 list, but the generated CPU `l1i` pointer used the pre-reversal index and landed on the ITLB. The helper computes the reversed cache indices and repairs the generated L1I/L1D bandwidth bindings after `config.sh`; both baseline and variant build paths now call it.
- Extended `scripts/storage_budget.py` and `docs/storage_budget.md` with logical field-width estimates for both EIP variants: 6,752 bytes and 13,504 bytes, each under the declared 32 KiB cap. These estimates exclude compiler padding and shared runtime state.

### Not yet tested or complete

- **Completed (C):** baseline and all five ready next-line/EIP variants compiled in Ubuntu 24.04 WSL against the pinned ChampSim revision; each variant passed config-diff checks. Builds now repair the generated CPU L1I pointer before compiling.
- **Completed (C activation smoke):** baseline and all five variants ran 1 M warm-up + 1 M simulation instructions on `charlie_0019`; corrected smoke JSON and stdout are in `logs/smoke/*bindingfix2*`. IPCs now differ: baseline 1.6995, EIP s64 1.7002, EIP s128 1.7019, next-line d1 1.7616, d2 1.7391, d4 1.7417. EIP issued 58,628 and 61,643 prefetches; next-line branch/request counters are nonzero. These are activation checks only, not performance conclusions.
- **Completed (C, download and integrity):** all six pilot traces (about 11.82 GiB) match their exact manifest sizes, and `gzip -t` passed on all six.
- **Completed (C, baseline survey):** all six pilot traces completed the preregistered 10 M warm-up + 50 M simulation baseline window. Parsed outputs are in `results/raw/baseline/` and `results/csv/survey.csv`; `traces/selected.csv` now has three training and three held-out traces. Across workloads, baseline IPC ranges from 0.425 to 1.096 and L1I MPKI from 4.14 to 15.36, so trace-level results are clearly distinct.
- **Completed (C, EIP sanity):** both EIP variants ran 1 M warm-up + 1 M simulation instructions on all three selected training traces (`charlie_0020`, `charlie_0007`, `yankee_0079`); each recorded nonzero branch events and prefetch requests. JSON and stdout are in `logs/smoke/*sanity*`.
- **Completed (C, training grid):** all five ready variants completed the preregistered 10 M warm-up + 50 M simulation window on the three training traces (15 runs). Raw ChampSim JSON and stdout/stderr are in `results/raw/<variant>/<trace>/`; parsed metrics are in `results/csv/metrics.csv`.
- **Completed (C, freeze selection):** training geometric mean speed-ups selected `l1i_nextline_d4` (1.141417; d1 1.123185, d2 1.133258) and `l1i_eip_s64_c2` (1.001984; s128 1.000432). Exact bootstrap intervals for the training sets are in `results/csv/geomean_ci.csv`; the EIP interval includes 1.0, so no training gain is claimed for EIP. These are pilot tuning results only.
- **Partial (C, held-out):** freeze commit `1d13266` is on `main`. An interrupted run left two distance-4 held-out JSON outputs (`charlie_0019`, `delta_0003`) in the Linux scratch checkout; the third distance-4 held-out trace (`yankee_0060`) and all three EIP held-out runs are missing. These partial outputs have not been copied into `results/` or analyzed. No simulator process was active when checked.
- **Still to complete (C):** run the missing distance-4 and all three EIP held-out simulations, collect the outputs in the repository, calculate held-out and combined confidence intervals, update the visualization and final interpretation, and finish the handoff/report materials. Run the fresh-clone workflow check if required by the final project checklist.
- **Explicitly left out (C):** no FDIP implementation was written, built, or tested; all four FDIP variants remain `pending` in `configs/grid.yaml`. The available Git refs include teammate A and B, but no teammate D branch or FDIP source to accept. No full 20-trace study or population-wide claim was attempted; this is the preregistered six-trace storage-limited pilot. Storage totals are logical source estimates and were not measured from compiled binaries. No final report or presentation deck is claimed complete.
- The full-window training results differ by trace and variant. The exact-bootstrap fallback enumerates the bootstrap distribution for samples up to six traces because NumPy is unavailable; the geometric-mean statistic and percentile definition are unchanged. The EIP training interval includes 1.0, so it does not establish an EIP gain. No held-out or generalization claims are recorded.

### GitHub handoff status

- Teammates A and B's work and Teammate C's implementation, training outputs, and freeze are on `main`. The Team C handoff in this note records what remains. Teammate D's contribution is not available to merge in the fetched refs.
