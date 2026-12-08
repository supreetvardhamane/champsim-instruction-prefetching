# Walkthrough: `l1i_nextline`

This module implements the next-line distance variant from the project plan. Its one parameter is the compile-time `L1I_NEXTLINE_DISTANCE` (default 1); the plan's d=1,2,4 variants can therefore be built from separate generated module directories.

## Source, in order

1. `champsim.h` and `util.h` provide ChampSim's module types and the prefetch request helper.
2. `<cstdint>` supplies fixed-width integer types.
3. The macro guard gives a usable default when the build does not provide a variant define; a generator can substitute the constant or emit the define per directory.
4. `static_assert` rejects a nonsensical zero or negative distance at compile time.
5. `prefetcher_initialize` is intentionally empty because this algorithm has no training or persistent state.
6. `prefetcher_cache_operate` receives each L1I access. Unused hook inputs are explicitly ignored.
7. The line size is 64 bytes, matching the project baseline configuration; this must be checked against the generated L1I config when teammate B integrates the module.
8. The byte address is converted to a cache-block number. Each iteration advances by one block and asks ChampSim to prefetch it, carrying through the hook metadata.
9. Returning the metadata unchanged avoids modifying metadata owned by other mechanisms.
10. `prefetcher_cache_fill` and `prefetcher_final_stats` have no work because the algorithm tracks neither fills nor counters.

## Scope and limitations

The module follows the supplied hook contract, but has not yet been compiled against the pinned ChampSim checkout. ChampSim releases differ in the exact module signature and address conversion helpers; validate against the pinned commit before claiming a successful build. The 64-byte line size is currently a declared baseline assumption, not queried dynamically. No result or performance claim is made here.
