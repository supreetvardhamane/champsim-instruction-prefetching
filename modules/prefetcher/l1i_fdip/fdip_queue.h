#ifndef L1I_FDIP_QUEUE_H
#define L1I_FDIP_QUEUE_H

#include <array>
#include <cstddef>
#include <cstdint>

// Small, allocation-free policy state used by the FDIP-style prefetcher.
// The recent ring ages duplicate suppression as new blocks are enqueued.
template <std::size_t Lookahead, std::size_t QueueCapacity,
          std::size_t RecentCapacity = 64>
class fdip_queue {
  static_assert(Lookahead > 0, "FDIP lookahead must be positive");
  static_assert(QueueCapacity > 0, "FDIP queue must have positive capacity");
  static_assert(RecentCapacity > 0, "FDIP recent filter must have positive capacity");

public:
  enum class enqueue_result { queued, duplicate, full };

private:
  std::array<uint64_t, QueueCapacity> queue_{};
  std::array<uint64_t, RecentCapacity> recent_{};
  std::size_t head_ = 0;
  std::size_t size_ = 0;
  std::size_t recent_next_ = 0;
  std::size_t recent_size_ = 0;

  bool seen_recently(uint64_t block) const
  {
    for (std::size_t i = 0; i < recent_size_; ++i) {
      if (recent_[i] == block)
        return true;
    }
    return false;
  }

  enqueue_result enqueue(uint64_t block)
  {
    if (seen_recently(block))
      return enqueue_result::duplicate;
    if (size_ == QueueCapacity)
      return enqueue_result::full;

    const auto tail = (head_ + size_) % QueueCapacity;
    queue_[tail] = block;
    ++size_;
    recent_[recent_next_] = block;
    recent_next_ = (recent_next_ + 1) % RecentCapacity;
    if (recent_size_ < RecentCapacity)
      ++recent_size_;
    return enqueue_result::queued;
  }

public:
  void reset()
  {
    queue_ = {};
    recent_ = {};
    head_ = 0;
    size_ = 0;
    recent_next_ = 0;
    recent_size_ = 0;
  }

  // A zero target represents a predicted fall-through in ChampSim's callback.
  // Fall-through queues one next-line block; a predicted target queues the
  // target and the remaining sequential lookahead blocks.
  template <typename ResultCounter>
  void observe_branch(uint64_t ip_block, uint64_t target_block,
                      ResultCounter&& count_result)
  {
    const uint64_t first = target_block == 0 ? ip_block + 1 : target_block;
    const std::size_t degree = target_block == 0 ? 1 : Lookahead;
    for (std::size_t i = 0; i < degree; ++i)
      count_result(enqueue(first + i));
  }

  bool empty() const { return size_ == 0; }
  std::size_t size() const { return size_; }
  constexpr std::size_t capacity() const { return QueueCapacity; }
  uint64_t front() const { return queue_[head_]; }

  void pop()
  {
    if (size_ == 0)
      return;
    head_ = (head_ + 1) % QueueCapacity;
    --size_;
  }
};

#endif
