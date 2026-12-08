# Prefetcher storage budget

Declared cap: 32 KiB per prefetcher. The next-line module has no persistent algorithmic tables or queues, so its added algorithmic storage is **0 bytes**. Compiler/runtime overhead is outside this algorithmic-state count.

| Family | Structure | Declared bytes | Within cap? |
|---|---|---:|:---:|
| next-line | No persistent algorithmic state | 0 | yes |

FDIP and EIP storage have not been independently accounted here; their implementers must supply exact entries and bit widths before reporting those totals. The accompanying `scripts/storage_budget.py` emits the same current next-line-only accounting and labels that scope.
