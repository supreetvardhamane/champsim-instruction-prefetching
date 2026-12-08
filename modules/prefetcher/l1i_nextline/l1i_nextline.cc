#include "champsim.h"
#include "util.h"

#include <cstdint>

// Compile-time distance is selected by gen_variants.py, keeping one module
// directory per ChampSim module name.
#ifndef L1I_NEXTLINE_DISTANCE
#define L1I_NEXTLINE_DISTANCE 1
#endif

static_assert(L1I_NEXTLINE_DISTANCE >= 1, "prefetch distance must be positive");

void prefetcher_initialize() {}

uint32_t prefetcher_cache_operate(champsim::address addr, champsim::address ip,
                                  uint8_t cache_hit, bool useful_prefetch,
                                  access_type type, uint32_t metadata_in)
{
  (void)ip;
  (void)cache_hit;
  (void)useful_prefetch;
  (void)type;

  // ChampSim's address type is byte-addressed. Align before advancing so a
  // demand anywhere in a cache line predicts the following lines only.
  constexpr uint64_t block_size = 64;
  const uint64_t block = static_cast<uint64_t>(addr) / block_size;
  for (uint32_t distance = 1; distance <= L1I_NEXTLINE_DISTANCE; ++distance)
    prefetch_line(champsim::address{(block + distance) * block_size}, true, metadata_in);

  return metadata_in;
}

void prefetcher_cache_fill(champsim::address, long, uint8_t, uint32_t) {}
void prefetcher_final_stats() {}
