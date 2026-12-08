#include "address.h"
#include "champsim.h"
#include "modules.h"

#include <cstdint>

#ifndef L1I_NEXTLINE_DISTANCE
#define L1I_NEXTLINE_DISTANCE 1
#endif
#ifndef L1I_NEXTLINE_MODULE_CLASS
#define L1I_NEXTLINE_MODULE_CLASS l1i_nextline
#endif

static_assert(L1I_NEXTLINE_DISTANCE >= 1, "prefetch distance must be positive");

struct L1I_NEXTLINE_MODULE_CLASS : public champsim::modules::prefetcher {
  using champsim::modules::prefetcher::prefetcher;

  uint32_t prefetcher_cache_operate(champsim::address addr, champsim::address ip,
                                    uint8_t cache_hit, bool useful_prefetch,
                                    access_type type, uint32_t metadata_in)
  {
    (void)ip;
    (void)cache_hit;
    (void)useful_prefetch;
    (void)type;
    const uint64_t block = static_cast<uint64_t>(addr) / 64;
    for (uint32_t distance = 1; distance <= L1I_NEXTLINE_DISTANCE; ++distance)
      prefetch_line(champsim::address{(block + distance) * 64}, true, metadata_in);
    return metadata_in;
  }

  uint32_t prefetcher_cache_fill(champsim::address, long, long, uint8_t,
                                 champsim::address, uint32_t metadata_in)
  {
    return metadata_in;
  }

  void prefetcher_final_stats() {}
};
