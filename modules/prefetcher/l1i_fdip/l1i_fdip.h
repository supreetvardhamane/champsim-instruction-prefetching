#ifndef L1I_FDIP_H
#define L1I_FDIP_H

#include "address.h"
#include "champsim.h"
#include "fdip_queue.h"
#include "modules.h"

#include <cstddef>
#include <cstdint>
#include <iostream>

#ifndef L1I_FDIP_LOOKAHEAD
#define L1I_FDIP_LOOKAHEAD 2
#endif
#ifndef L1I_FDIP_QUEUE_DEPTH
#define L1I_FDIP_QUEUE_DEPTH 16
#endif
#ifndef L1I_FDIP_MODULE_CLASS
#define L1I_FDIP_MODULE_CLASS l1i_fdip
#endif

static_assert(L1I_FDIP_LOOKAHEAD == 2 || L1I_FDIP_LOOKAHEAD == 4,
              "FDIP lookahead must be 2 or 4");
static_assert(L1I_FDIP_QUEUE_DEPTH == 16 || L1I_FDIP_QUEUE_DEPTH == 32,
              "FDIP queue depth must be 16 or 32");

struct L1I_FDIP_MODULE_CLASS : public champsim::modules::prefetcher {
  using champsim::modules::prefetcher::prefetcher;

private:
  static constexpr uint64_t block_size = 64;
  using Queue = fdip_queue<L1I_FDIP_LOOKAHEAD, L1I_FDIP_QUEUE_DEPTH>;
  Queue queue{};
  uint64_t branch_events = 0;
  uint64_t predicted_taken = 0;
  uint64_t predicted_fallthrough = 0;
  uint64_t blocks_queued = 0;
  uint64_t duplicates_filtered = 0;
  uint64_t queue_full_drops = 0;
  uint64_t requests_attempted = 0;
  uint64_t requests_accepted = 0;
  std::size_t peak_queue_occupancy = 0;

public:
  void prefetcher_initialize();
  void prefetcher_branch_operate(champsim::address ip, uint8_t branch_type,
                                 champsim::address branch_target);
  void prefetcher_cycle_operate();
  void prefetcher_final_stats();
};

static_assert(champsim::modules::prefetcher::has_branch_operate<
                  L1I_FDIP_MODULE_CLASS, champsim::address, uint8_t,
                  champsim::address>,
              "ChampSim must detect the instruction branch callback");

#endif
