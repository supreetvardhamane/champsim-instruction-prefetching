#include "fdip_queue.h"

#include <cassert>
#include <cstdint>
#include <vector>

int main()
{
  using queue_type = fdip_queue<4, 3, 4>;
  queue_type q;
  std::vector<queue_type::enqueue_result> results;
  const auto record = [&results](queue_type::enqueue_result r) {
    results.push_back(r);
  };

  // A taken prediction queues target + lookahead, bounded by queue capacity.
  q.observe_branch(10, 100, record);
  assert(q.size() == 3);
  assert(q.front() == 100);
  assert((results == std::vector<queue_type::enqueue_result>{
                         queue_type::enqueue_result::queued,
                         queue_type::enqueue_result::queued,
                         queue_type::enqueue_result::queued,
                         queue_type::enqueue_result::full}));

  // FIFO issue order and duplicate filtering across queued and issued blocks.
  q.pop();
  assert(q.front() == 101);
  q.pop();
  results.clear();
  q.observe_branch(40, 101, record);
  assert(q.size() == 3);
  assert(q.front() == 102);
  assert(results[0] == queue_type::enqueue_result::duplicate);
  assert(results[1] == queue_type::enqueue_result::duplicate);
  assert(results[2] == queue_type::enqueue_result::queued);
  assert(results[3] == queue_type::enqueue_result::queued);

  // A zero target denotes fall-through and adds exactly one next block.
  q.reset();
  results.clear();
  q.observe_branch(55, 0, record);
  assert(q.size() == 1);
  assert(q.front() == 56);

  // A recent entry ages out after the filter's fixed number of insertions.
  q.reset();
  q.observe_branch(0, 7, record); // retains 7, 8, 9, then full at 10
  q.pop();
  q.pop();
  q.pop();
  q.observe_branch(0, 100, record); // four new IDs evict 7 from the recent ring
  q.pop();
  q.pop();
  q.pop();
  results.clear();
  q.observe_branch(20, 7, record);
  assert(results.front() == queue_type::enqueue_result::queued);
  assert(q.front() == 7);
}
