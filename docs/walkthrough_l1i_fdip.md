# Walkthrough: `l1i_fdip`

This FDIP-style approximation uses the predicted branch path to build a small
FIFO of instruction-cache blocks, then issues at most one request each
`prefetcher_cycle_operate` call.

## Branch path and queue

- ChampSim passes the predicted target to `prefetcher_branch_operate`; a zero
  target denotes a predicted fall-through in the pinned CPU implementation.
- A predicted target adds the target block and the next `L - 1` sequential
  blocks (`L` is 2 or 4). A fall-through adds the next block after the branch
  PC. Addresses are converted to 64-byte blocks.
- The compile-time FIFO depth is 16 or 32. A 64-entry recent-block ring
  filters duplicates; entries age out as new blocks are accepted.
- On each cache cycle the module checks the channel-0 prefetch-queue occupancy
  and MSHR occupancy before issuing. It stalls at a full PQ or 90% MSHR use,
  lowers fill priority above 50% MSHR use, and tries one queued block per
  cycle. It removes an attempted block even when ChampSim rejects the request,
  so one duplicate or late request cannot stall the queue indefinitely.

## Variant grid

The four generated variants cover lookahead `L ∈ {2, 4}` and FIFO depth
`Q ∈ {16, 32}`. `scripts/gen_variants.py` bakes both constants into a unique
module class for each overlay.

## Unit testing

`scripts/test_fdip_queue.sh` compiles the production queue policy with strict
warnings and tests target sequencing, bounded capacity, FIFO order, duplicate
filtering, fall-through behavior, and recent-ring aging. The simulator build
and trace runs additionally exercise the ChampSim callback and request path.

## Scope and limitations

This is not a decoupled fetch-target queue and does not model a complete
front-end fetch engine. The pinned branch callback exposes the predicted
target but not the predicted direction separately, so a zero target is used
as the fall-through signal. It also starts the fall-through stream at the next
cache block rather than decoding instruction length. The recent filter uses
64 raw block tags (no tag compression). These choices are visible in counters
and accounted for in the source-state budget.
