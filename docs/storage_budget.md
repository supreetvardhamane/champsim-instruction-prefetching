# Prefetcher storage budget

Declared cap: 32 KiB per prefetcher. Counts below are calculated from declared structures; runtime/compiler overhead is excluded.

| Family | Structure | Declared bytes | Within cap? |
|---|---|---:|:---:|
| next-line | No persistent algorithmic state | 0 | yes |
| FDIP q16 | 16 FIFO tags + 64 recent tags + 22 cursor/size bits | 643 | yes |
| FDIP q32 | 32 FIFO tags + 64 recent tags + 24 cursor/size bits | 771 | yes |
| EIP s64 c2 | 64 sets × 4 ways × 211 bits (source tag, valid bit, two destination tags/confidence/valid) | 6752 | yes |
| EIP s128 c2 | 128 sets × 4 ways × 211 bits (source tag, valid bit, two destination tags/confidence/valid) | 13504 | yes |

Counts use logical field widths and round each complete implementation up to a byte; compiler padding and ChampSim/runtime overhead are excluded. FDIP counts its fixed FIFO and recent-block ring; EIP uses 64-bit block numbers, 8-bit confidence fields, and explicit valid bits. These are declared algorithmic-state estimates, not measured binary footprints.
