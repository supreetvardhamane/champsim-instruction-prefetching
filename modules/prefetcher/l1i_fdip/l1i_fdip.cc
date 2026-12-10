#include "l1i_fdip.h"

#include "cache.h"

void L1I_FDIP_MODULE_CLASS::prefetcher_initialize()
{
  queue.reset();
  branch_events = 0;
  predicted_taken = 0;
  predicted_fallthrough = 0;
  blocks_queued = 0;
  duplicates_filtered = 0;
  queue_full_drops = 0;
  requests_attempted = 0;
  requests_accepted = 0;
  peak_queue_occupancy = 0;
}

void L1I_FDIP_MODULE_CLASS::prefetcher_branch_operate(
    champsim::address ip, uint8_t branch_type,
    champsim::address branch_target)
{
  (void)branch_type;
  ++branch_events;
  const auto ip_block = ip.to<uint64_t>() / block_size;
  const auto target_address = branch_target.to<uint64_t>();
  if (target_address == 0)
    ++predicted_fallthrough;
  else
    ++predicted_taken;

  queue.observe_branch(ip_block, target_address / block_size,
                       [this](Queue::enqueue_result result) {
                         switch (result) {
                         case Queue::enqueue_result::queued:
                           ++blocks_queued;
                           break;
                         case Queue::enqueue_result::duplicate:
                           ++duplicates_filtered;
                           break;
                         case Queue::enqueue_result::full:
                           ++queue_full_drops;
                           break;
                         }
                       });
  if (queue.size() > peak_queue_occupancy)
    peak_queue_occupancy = queue.size();
}

void L1I_FDIP_MODULE_CLASS::prefetcher_cycle_operate()
{
  if (queue.empty())
    return;

  // Respect both the L1I prefetch queue and miss capacity. A rejected
  // prefetch is retired from this small queue rather than blocking later
  // addresses indefinitely; PQ/MSHR pressure throttles before attempting it.
  const auto pq_sizes = intern_->get_pq_size();
  const auto pq_occupancy = intern_->get_pq_occupancy();
  if (pq_sizes.empty() || pq_occupancy.empty() || pq_sizes[0] == 0 ||
      pq_occupancy[0] >= pq_sizes[0] ||
      intern_->get_mshr_occupancy_ratio() >= 0.9)
    return;

  const auto mshr_ratio = intern_->get_mshr_occupancy_ratio();
  const bool fill_this_level = mshr_ratio < 0.5;
  const champsim::address address{queue.front() * block_size};
  ++requests_attempted;
  if (prefetch_line(address, fill_this_level, 0))
    ++requests_accepted;
  queue.pop();
}

void L1I_FDIP_MODULE_CLASS::prefetcher_final_stats()
{
  std::cout << "FDIP branch events: " << branch_events
            << " predicted taken: " << predicted_taken
            << " fallthrough: " << predicted_fallthrough
            << " blocks queued: " << blocks_queued
            << " duplicates filtered: " << duplicates_filtered
            << " queue full drops: " << queue_full_drops
            << " peak queue occupancy: " << peak_queue_occupancy
            << " requests attempted: " << requests_attempted
            << " accepted: " << requests_accepted
            << " remaining: " << queue.size() << '\n';
}
