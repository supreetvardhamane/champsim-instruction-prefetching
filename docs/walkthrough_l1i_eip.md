# Walkthrough: `l1i_eip`

This is a bounded branch-target entangling approximation with 64-set and
128-set variants, four ways per set, two destinations per source, and a
confidence threshold of two.

## Pinned ChampSim API constraint

At ChampSim commit `6513c5c45212ca677a9f046a51f278a70b0360f0`,
`CACHE::try_hit` deliberately skips `prefetcher_cache_operate` for instruction
requests (`module_is_instr`). The instruction-side module instead receives
`prefetcher_branch_operate(ip, branch_type, predicted_target)` from the CPU's
branch-prediction path. Therefore, the module trains only on observed predicted
branch source/target pairs and issues a target prefetch once that pair reaches
the confidence threshold. A zero predicted target is ignored.

The pinned DPC-4 generated CPU `l1i` pointer initially lands on the ITLB because
the generated cache list is reversed after pointer indices are calculated.
`scripts/fix_cpu_cache_bindings.py` corrects that binding after `config.sh` and
before each build; without it, EIP receives no branch callbacks.

## Mechanism

1. Convert the branch IP and predicted target to 64-byte block numbers.
2. Index the source table by source block modulo the configured set count, and
   search four ways for an exact source tag.
3. On a repeated source→target pair, saturate its confidence at three. New
   destinations use one of two slots; a full pair replaces the lower-confidence
   destination. A new source replaces one way in its set.
4. Issue `prefetch_line` for every learned destination at or above confidence
   two. ChampSim's L1I issued/useful counters provide the run-level outcomes.

## Deviations and limits

- This is not a reproduction of either published EIP implementation. The pinned
  API does not expose instruction cache accesses to `prefetcher_cache_operate`,
  so this port uses branch-target correlations instead of miss-latency and
  access-history correlations. That is a material method deviation and must be
  kept visible in reports.
- The table uses modulo indexing, two destination slots, a 2-bit saturating
  confidence value, and round-robin source replacement. It omits paper-specific
  filtering, throttling, and replacement behavior.
- The 64-byte line size matches the pinned baseline config. Storage numbers in
  `docs/storage_budget.md` are logical field-width estimates, not measured
  binary footprints.
- A functional activation smoke check must observe L1I prefetch requests before
  performance results are interpreted. Full-window train/held-out results and
  confidence intervals remain separate from that check.
