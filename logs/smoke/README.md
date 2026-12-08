# First-trace smoke runs

Run dates: 8–9 Dec 2026. ChampSim `6513c5c45212ca677a9f046a51f278a70b0360f0`,
Ubuntu 24.04 WSL2, GCC 13.3.0. Trace: `gtrace_v2/charlie/charlie_0019.champsim.gz`,
manifest and downloaded size 1,641,896,848 bytes.

Commands used 1,000,000 warm-up and 1,000,000 simulation instructions:

```bash
bin/1C.fullBW.baseline --warmup-instructions 1000000 --simulation-instructions 1000000 --json logs/smoke/baseline_charlie_0019.json <trace>
bin/1C.fullBW.l1i_eip_s64_c2 --warmup-instructions 1000000 --simulation-instructions 1000000 --json logs/smoke/eip_s64_charlie_0019.json <trace>
bin/1C.fullBW.l1i_eip_s128_c2 --warmup-instructions 1000000 --simulation-instructions 1000000 --json logs/smoke/eip_s128_charlie_0019.json <trace>
```

All three runs exited successfully. Each JSON reports 1,000,005 ROI instructions,
588,405 cycles, 2,159 L1I demand misses, and zero L1I prefetches. The output
files have the same SHA-256 (`4866c578337dbcba35b170b7f29262344bd764e6146cfc2376afbf527115a54f`).
This short run confirms that the binaries execute on the trace; it is not a
performance result. ChampSim printed its VMEM-size warning and trace BTB
return-target warnings, but both simulations completed.
