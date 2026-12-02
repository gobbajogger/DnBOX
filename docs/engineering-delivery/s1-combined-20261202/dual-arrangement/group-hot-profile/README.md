# Exact grouped callbacks: locate the remaining work

Group candidate at the previous #1038 checkpoint; same read-only strict direct emulator, 8.5 seconds, phase 0, full #867 + #900 loads. The passive stage replay and passive PC frequency replay each match all four complete files (DAC, raw independent DMA, terminal RAM and NOR) against the ordinary replay on each model. Earlier scratch ENOSPC runs were discarded and rerun, not used as complete evidence.

Peak Pro is 12.726 ms at edge 373, mask 0x06; peak Elite is 12.975 ms at edge 377, mask 0x0a. Each callback partitions 184 + 72 + 256 frames. On Elite the ordered 808-published to synth-A-mixed intervals sum to 6.245 ms; another 1.603 ms to the B-ready order marker and 1.138 ms to the final tail publication (includes BREAK, joins and setup). The B synthesis ran privately overlapping the A synthesis. Subtracting arbitrary simultaneous stage intervals or treating each as a DSP-only total is not valid. Optimizing only the global tail cannot close the Elite 2.166 ms gap.

Run `observer.patch` with the pinned emulator and `FM1_DNBOX_PC_COUNTS` set to the model's window, strict mode and fresh `REPLAY_VARIANT=pc-count`. Use `count-functions.py <case-dir> <elf>` to require full exact parity and map executed PCs through the verified permanent SRAM offset. The numbers are **interpreter fetched instructions**, not cycles, hardware timings, or independently additive critical-path time. A shared helper can be called from more than one engine or stage. The instruction counters live only in the host and cannot modify scheduling decisions.

| Model and core | Generic voice | Combined Room finish path | Phaser channel | 909 main + snare |
|---|---:|---:|---:|---:|
| Pro C0 | 951,541 | 241,582 | 119,808 | 304,038 + 90,031 |
| Pro C1 | 836,628 | 241,622 | 119,808 | not assigned |
| Elite C0 | 836,628 | 241,622 | 119,808 | 304,038 + 90,031 |
| Elite C1 | 951,541 | 241,582 | 119,808 | not assigned |

The C1 three 808 bodies account for 230,912 fetches. The active delay took back the previous code lease, so those kernels run from XIP. A separate layout audit is evaluating whether literal-preserving permanent placement is possible without touching the delay, pool or controller boundaries. Another independent direction pairs the phaser's exact independent Horner polynomials, not changing its modulation or FX state.

Additional grouped #657 + Chicago at phase 0 for 8.5s: 10.626/10.648 ms Elite/Pro, zero firmware XRUNs, zero failed edges independently on all 671 scored edges per run, same model-to-model DAC bytes. It still invoked guard once on each and is **not** a qualifying release row. Both hard dual rows also fail. No firmware defaults or release changed.
