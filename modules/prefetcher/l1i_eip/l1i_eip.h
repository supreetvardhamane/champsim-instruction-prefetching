#ifndef L1I_EIP_H
#define L1I_EIP_H

#include "address.h"
#include "champsim.h"
#include "modules.h"

#include <array>
#include <cstddef>
#include <cstdint>
#include <iostream>

#ifndef L1I_EIP_TABLE_SETS
#define L1I_EIP_TABLE_SETS 64
#endif
#ifndef L1I_EIP_CONFIDENCE
#define L1I_EIP_CONFIDENCE 2
#endif
#ifndef L1I_EIP_MODULE_CLASS
#define L1I_EIP_MODULE_CLASS l1i_eip
#endif

static_assert(L1I_EIP_TABLE_SETS > 0, "EIP table must have at least one set");
static_assert(L1I_EIP_CONFIDENCE >= 1 && L1I_EIP_CONFIDENCE <= 3,
              "EIP confidence threshold must be in [1, 3]");

struct L1I_EIP_MODULE_CLASS : public champsim::modules::prefetcher {
  using champsim::modules::prefetcher::prefetcher;

private:
  static constexpr uint64_t block_size = 64;
  static constexpr std::size_t table_ways = 4;
  static constexpr std::size_t destinations_per_source = 2;

  struct Destination {
    uint64_t block = 0;
    uint8_t confidence = 0;
    bool valid = false;
  };
  struct Entanglement {
    uint64_t source = 0;
    std::array<Destination, destinations_per_source> destinations{};
    bool valid = false;
  };

  using Set = std::array<Entanglement, table_ways>;
  std::array<Set, L1I_EIP_TABLE_SETS> entanglements{};
  std::size_t replacement_cursor = 0;
  uint64_t branch_events = 0;
  uint64_t target_pairs = 0;
  uint64_t requests_attempted = 0;
  uint64_t requests_accepted = 0;

  static uint64_t block_number(champsim::address addr)
  {
    return addr.to<uint64_t>() / block_size;
  }

  static std::size_t set_index(uint64_t source)
  {
    return static_cast<std::size_t>(source % L1I_EIP_TABLE_SETS);
  }

  Entanglement* find_source(uint64_t source)
  {
    auto& set = entanglements[set_index(source)];
    for (auto& entry : set)
      if (entry.valid && entry.source == source)
        return &entry;
    return nullptr;
  }

  void train(uint64_t source, uint64_t destination)
  {
    if (source == destination)
      return;

    auto& set = entanglements[set_index(source)];
    Entanglement* entry = find_source(source);
    if (entry == nullptr) {
      entry = &set[replacement_cursor];
      replacement_cursor = (replacement_cursor + 1) % table_ways;
      *entry = {};
      entry->source = source;
      entry->valid = true;
    }

    for (auto& link : entry->destinations) {
      if (link.valid && link.block == destination) {
        if (link.confidence < 3)
          ++link.confidence;
        return;
      }
    }

    for (auto& link : entry->destinations) {
      if (!link.valid) {
        link = {destination, 1, true};
        return;
      }
    }

    auto& victim = entry->destinations[0].confidence <= entry->destinations[1].confidence
                       ? entry->destinations[0]
                       : entry->destinations[1];
    victim = {destination, 1, true};
  }

public:
  void prefetcher_initialize()
  {
    entanglements = {};
    replacement_cursor = 0;
    branch_events = 0;
    target_pairs = 0;
    requests_attempted = 0;
    requests_accepted = 0;
  }

  void prefetcher_branch_operate(champsim::address ip, uint8_t branch_type,
                                 champsim::address branch_target)
  {
    (void)branch_type;
    ++branch_events;
    const uint64_t target_address = branch_target.to<uint64_t>();
    if (target_address == 0)
      return;

    const uint64_t source = block_number(ip);
    const uint64_t destination = block_number(branch_target);
    ++target_pairs;
    train(source, destination);

    if (auto* entry = find_source(source)) {
      for (const auto& link : entry->destinations) {
        if (link.valid && link.confidence >= L1I_EIP_CONFIDENCE) {
          ++requests_attempted;
          requests_accepted += prefetch_line(champsim::address{link.block * block_size}, true, 0);
        }
      }
    }
  }

  void prefetcher_final_stats()
  {
    std::cout << "EIP branch events: " << branch_events
              << " target pairs: " << target_pairs
              << " requests attempted: " << requests_attempted
              << " accepted: " << requests_accepted << '\n';
  }
};

static_assert(champsim::modules::prefetcher::has_branch_operate<
                  L1I_EIP_MODULE_CLASS, champsim::address, uint8_t, champsim::address>,
              "ChampSim must detect the instruction branch callback");

#endif
