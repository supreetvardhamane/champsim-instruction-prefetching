# Blockers and pending integration

- **BLOCKED: ChampSim build and 1 M instruction smoke run.** No `extern/ChampSim` checkout or build environment exists in this workspace. Module signatures must be checked against the team's pinned ChampSim commit before compilation can be reported.
- **BLOCKED: trace runs and result analysis.** No trace manifest, traces, baseline outputs, or prefetcher outputs are present. No experimental values or plots are claimed.
- **Pending:** the next-line module assumes 64-byte L1I lines and a hook shape from the supplied plan. Confirm both against the pinned source/config and adjust as needed.
- **Pending:** parse_stats.py requires validation against actual ChampSim JSON output. Its field aliases are defensive guesses and should not be treated as validated parsing.
- **Pending:** literature gap search in Google Scholar/arXiv and DPC4 `final-versions/` / slides has not been conducted from the repository. The gap statement remains provisional.
