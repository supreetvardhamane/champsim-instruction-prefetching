#include "champsim.h"
#include "util.h"

#include <array>
#include <cstddef>
#include <cstdint>

// EIP parameters are compile-time constants; gen_variants.py bakes them into
// separate ChampSim module directories.
#ifndef L1I_EIP_TABLE_SETS
#define L1I_EIP_TABLE_SETS 64
#endif
#ifndef L1I_EIP_CONFIDENCE
#define L1I_EIP_CONFIDENCE 2
#endif

static_assert(L1I_EIP_TABLE_SETS > 0, "EIP table must have at least one set");
static_assert(L1I_EIP_CONFIDENCE >= 1 && L1I_EIP_CONFIDENCE <= 3,
              "EIP confidence threshold must be in [1, 3]");

namespace {
constexpr uint64_t block_size = 64;
constexpr std::size_t table_ways = 4;
constexpr std::size_t destinations_per_source = 2;
constexpr std::size_t history_entries = 64;
constexpr std::size_t pending_entries = 16;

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

struct HistoryEntry {
  uint64_t block = 0;
  uint64_t tick = 0;
  bool valid = false;
};

struct PendingMiss {
  uint64_t block = 0;
  uint64_t start_tick = 0;
  bool valid = false;
};

using Set = std::array<Entanglement, table_ways>;
std::array<Set, L1I_EIP_TABLE_SETS> entanglements{};
std::array<HistoryEntry, history_entries> history{};
std::array<PendingMiss, pending_entries> pending{};
uint64_t tick = 0;
std::size_t history_cursor = 0;
std::size_t replacement_cursor = 0;
std::size_t table_cursor = 0;

uint64_t block_number(champsim::address addr)
{
  return static_cast<uint64_t>(addr) / block_size;
}

std::size_t set_index(uint64_t source)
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

void remember_access(uint64_t block)
{
  history[history_cursor] = {block, tick, true};
  history_cursor = (history_cursor + 1) % history.size();
}

void remember_miss(uint64_t block)
{
  for (auto& entry : pending) {
    if (entry.valid && entry.block == block) {
      entry.start_tick = tick;
      return;
    }
  }
  pending[replacement_cursor] = {block, tick, true};
  replacement_cursor = (replacement_cursor + 1) % pending.size();
}

uint64_t take_miss_latency(uint64_t block)
{
  for (auto& entry : pending) {
    if (entry.valid && entry.block == block) {
      const uint64_t latency = tick >= entry.start_tick ? tick - entry.start_tick : 0;
      entry.valid = false;
      return latency;
    }
  }
  return 0;
}

void train(uint64_t source, uint64_t destination)
{
  if (source == destination)
    return;

  auto& set = entanglements[set_index(source)];
  Entanglement* entry = find_source(source);
  if (entry == nullptr) {
    entry = &set[table_cursor % table_ways];
    table_cursor = (table_cursor + 1) % table_ways;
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

void train_from_fill(uint64_t destination, uint64_t latency)
{
  // Choose the most recent earlier instruction block whose age covers the
  // observed miss delay; the source is always historical, never future data.
  const HistoryEntry* source = nullptr;
  for (const auto& candidate : history) {
    if (!candidate.valid || candidate.block == destination || candidate.tick > tick)
      continue;
    if (tick - candidate.tick < latency)
      continue;
    if (source == nullptr || candidate.tick > source->tick)
      source = &candidate;
  }
  if (source != nullptr)
    train(source->block, destination);
}
} // namespace

void prefetcher_initialize()
{
  tick = 0;
  history_cursor = 0;
  replacement_cursor = 0;
  table_cursor = 0;
  entanglements = {};
  history = {};
  pending = {};
}

uint32_t prefetcher_cache_operate(champsim::address addr, champsim::address ip,
                                  uint8_t cache_hit, bool useful_prefetch,
                                  access_type type, uint32_t metadata_in)
{
  (void)ip;
  (void)useful_prefetch;
  (void)type;

  const uint64_t block = block_number(addr);
  remember_access(block);

  if (!cache_hit)
    remember_miss(block);

  if (auto* entry = find_source(block)) {
    for (const auto& destination : entry->destinations) {
      if (destination.valid && destination.confidence >= L1I_EIP_CONFIDENCE)
        prefetch_line(champsim::address{destination.block * block_size}, true, metadata_in);
    }
  }

  return metadata_in;
}

void prefetcher_cache_fill(champsim::address addr, long, uint8_t, uint32_t)
{
  const uint64_t destination = block_number(addr);
  const uint64_t latency = take_miss_latency(destination);
  if (latency != 0)
    train_from_fill(destination, latency);
}

void prefetcher_cycle_operate()
{
  ++tick;
}

void prefetcher_final_stats() {}
