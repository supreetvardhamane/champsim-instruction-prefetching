# Walkthrough: `l1i_eip`

This is a mechanism-faithful, simplified entangling-style instruction prefetcher. The variants differ in the number of source-table sets (64 or 128); both use a confidence threshold of 2 and four ways per set.

## Source, in order

1. `address.h`, `champsim.h`, and `modules.h` provide the address type, module API, and native prefetcher base class. The source implements the pinned class-based hooks and both EIP variants compiled against ChampSim commit `6513c5c`.
2. `<array>`, `<cstddef>`, and `<cstdint>` provide fixed-size tables and explicit integer widths; all algorithmic state is statically allocated.
3. `L1I_EIP_TABLE_SETS` and `L1I_EIP_CONFIDENCE` are compile-time variant parameters. Defaults permit a standalone 64-set, confidence-2 module.
4. The constants declare four ways, two destination links per source, a 64-entry access history, a 16-entry pending-miss table, and 64-byte L1I blocks, as configured in the pinned baseline.
5. `Destination` stores a destination block, a saturating 0–3 confidence value, and validity. `Entanglement` stores a source block, two destinations, and validity. `HistoryEntry` records a recent block and cycle tick. `PendingMiss` records the first observed miss tick for a block.
6. `block_number` converts byte addresses to 64-byte block numbers. `set_index` hashes by modulo table size; `find_source` checks all four ways for an exact source tag.
7. `remember_access` inserts a source candidate into the circular history. `remember_miss` inserts or refreshes the start tick in the bounded pending table. If it is full, the next slot is replaced.
8. `take_miss_latency` removes a matching pending record and returns elapsed cycle ticks. A fill without a matching record is not used for training.
9. `train` looks up or allocates a source entry. A repeated source→destination observation increments confidence up to 3. A new destination uses a free slot or replaces the lower-confidence destination.
10. `train_from_fill` scans history and chooses the most recent different block accessed at least the observed miss latency earlier. It only uses recorded past accesses; it does not inspect future instructions or trace contents.
11. `prefetcher_initialize` clears the tables and cursors for a fresh run.
12. `prefetcher_cache_operate` records the accessed block, tracks misses, and, when the block is an entangled source, issues each destination whose confidence meets the configured threshold. Metadata is passed through unchanged.
13. `prefetcher_cache_fill` matches a fill to a pending miss and learns a source→destination link when a nonzero latency was observed.
14. `prefetcher_cycle_operate` advances the logical cycle clock used by the history and latency measurements. `prefetcher_final_stats` has no additional counters to print.

## Deviations and limits

- This is a simplified port based on the project plan, not a reproduction of either published EIP implementation. The implementation keeps at most two destinations per source and uses a 2-bit saturating confidence field; it omits paper-specific filtering, throttling, and replacement details.
- The pending-miss table is bounded to 16 records. Evicted records cannot train the table. The pinned six-argument fill hook includes a prefetch indicator, which this implementation currently ignores.
- Latency is measured in calls to `prefetcher_cycle_operate`, and history is sampled on L1I accesses. Both variants compiled and EIP s64 completed a 1 M + 1 M smoke run; that run issued zero L1I prefetches, so no claim is made that the training policy is effective.
- The implementation uses modulo set indexing and static table storage. The 64-byte line size was checked against the generated baseline configuration.
- Full-window sanity checks, tuning, and held-out runs remain pending. No performance claim is made.
