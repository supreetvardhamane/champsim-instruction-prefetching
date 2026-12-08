# Walkthrough: `l1i_nextline`

This instruction-side next-line family builds degrees 1, 2, and 4 from the
compile-time `L1I_NEXTLINE_DISTANCE` parameter.

## Pinned ChampSim API behavior

At ChampSim commit `6513c5c45212ca677a9f046a51f278a70b0360f0`, instruction
cache accesses do not invoke `prefetcher_cache_operate`; the CPU calls the L1I
module's `prefetcher_branch_operate` when it predicts a branch. The module uses
the predicted target block as the stream start (or the fall-through block when
no target is predicted), then issues the configured number of consecutive
instruction-line prefetches.

The pinned DPC-4 generator also reverses its generated cache list while leaving
the CPU's `l1i` pointer on the old index, which routes that callback to the
ITLB's no-op module. `scripts/fix_cpu_cache_bindings.py` corrects the generated
pointer after `config.sh`; both build paths invoke it before compiling. Without
this correction, the configured L1I module receives no branch events.

## Source, in order

1. `l1i_nextline.h` declares the class ChampSim instantiates. Variant headers
   set a unique class name and distance before including the base declaration.
2. The branch callback converts the predicted target or fall-through IP to a
   64-byte block address.
3. The loop requests `L1I_NEXTLINE_DISTANCE` consecutive blocks with
   `prefetch_line`; no persistent algorithmic state is required.

## Scope and limitations

- This is an instruction-side branch-triggered next-line approximation. It is
  not called on every I-cache access because the pinned simulator filters those
  accesses from the cache prefetcher callback.
- The 64-byte line size matches the pinned baseline config.
- Build validation must confirm the generated L1I config names the selected
  module and that the generated CPU `l1i` pointer resolves to `cpu0_L1I`;
  execution validation must confirm nonzero branch and L1I prefetch counters.
