#ifndef L1I_NEXTLINE_H
#define L1I_NEXTLINE_H

#include "address.h"
#include "champsim.h"
#include "modules.h"

#include <cstdint>
#include <iostream>

#ifndef L1I_NEXTLINE_DISTANCE
#define L1I_NEXTLINE_DISTANCE 1
#endif
#ifndef L1I_NEXTLINE_MODULE_CLASS
#define L1I_NEXTLINE_MODULE_CLASS l1i_nextline
#endif

static_assert(L1I_NEXTLINE_DISTANCE >= 1, "prefetch distance must be positive");

struct L1I_NEXTLINE_MODULE_CLASS : public champsim::modules::prefetcher {
  using champsim::modules::prefetcher::prefetcher;

private:
  uint64_t branch_events = 0;
  uint64_t requests_attempted = 0;
  uint64_t requests_accepted = 0;

public:
  void prefetcher_initialize()
  {
    branch_events = 0;
    requests_attempted = 0;
    requests_accepted = 0;
  }

  void prefetcher_branch_operate(champsim::address ip, uint8_t branch_type,
                                 champsim::address branch_target)
  {
    (void)branch_type;
    ++branch_events;
    const uint64_t target = branch_target.to<uint64_t>();
    const uint64_t base_block = target == 0
                                    ? ip.to<uint64_t>() / 64 + 1
                                    : target / 64;
    for (uint32_t offset = 0; offset < L1I_NEXTLINE_DISTANCE; ++offset) {
      ++requests_attempted;
      requests_accepted += prefetch_line(champsim::address{(base_block + offset) * 64}, true, 0);
    }
  }

  void prefetcher_final_stats()
  {
    std::cout << "nextline branch events: " << branch_events
              << " requests attempted: " << requests_attempted
              << " accepted: " << requests_accepted << '\n';
  }
};

static_assert(champsim::modules::prefetcher::has_branch_operate<
                  L1I_NEXTLINE_MODULE_CLASS, champsim::address, uint8_t, champsim::address>,
              "ChampSim must detect the instruction branch callback");

#endif
