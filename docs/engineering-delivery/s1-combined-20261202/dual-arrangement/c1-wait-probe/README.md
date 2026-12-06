# Pro #867 + #900: the 909-to-808 stage barrier is not a scheduling win

Test-only observer, no firmware or default build change. Compare the same 8.5 s, phase-0 Pro full arrangement: six held roots per Synth One lane, authored effects and the existing drum/BREAK tape (not a claim of continuous 12 sounding voices). Use the already linked inlining recipe, forced-routing diagnostic and exact images in pins.txt. The unmodified witness runner is the existing d4afcda public emulator with strict independent DMA and passive RAM observers, not a hardware test.

Build that runner with observer.patch added. Use `FM1_DNBOX_C1_PC_WINDOW=12672000000:14976000000 REPLAY_VARIANT=pcobserve DNBOX_FM1_LIVE=<new-runner> bash witness-mixed-observer.sh <configuration> pro p867-900-directpair 8500 0` against the existing normal and causal-memory runs. On each, run `python3 analyze.py <case-dir> <configuration>.words`. The script requires exact DAC, raw DMA, terminal RAM and NOR matches before joining the PC marks to independent RAM publications. No raw audio or firmware package is included in this checkpoint.

Core 1 clocks its slice separately. The outer clock can stay the same across C1 invocations, and slice-local spent can reset. The analyzer uses stage visibility at entry and the established outer clock for cross-event reporting, not a fabricated shared timestamp. The observer logs only four exact pinned Pro PCs. Do not use it unchanged on different ELFs. Relocation delta was zero at every sampled marker.

| Routing | Paired spans | 909 stage already visible at 808 wait entry | Largest outer-clock entry→return | 909 lead at edge 378 (184/72/256 frames) |
|---|---:|---:|---:|---|
| Forced C1 808+A | 90 | 90 | 4.863 µs | 418.356 / 228.376 / 554.314 µs |
| Forced C1 808+B | 90 | 90 | 5.412 µs | 428.201 / 231.877 / 555.280 µs |
| Adaptive inline | 90 | 90 | 5.391 µs | 444.042 / 229.114 / 555.863 µs |

Across 270 observed spans, stage 1 was already visible at every entry. No 808 work can be recovered by moving the bass into a 909 barrier wait that did not occur. Edge 378 showed no outer clock movement during the wait call for any route. This conclusion is scoped to this exact load window and tested routing; the stage machine, independent DMA results and release gate are unchanged.

The separate previously collected e378 schedule markers also bound an ideal overlap of old global tail with the following subspan: at most 0.70 ms across the first two tails (whole mix_4→tail_done time, already an overestimate). The last tail has no following subspan in its callback. This does not close the ≈2.16 ms deficit. Treat it as a secondary path, and focus next on substantial repeated work across held Synth One voices while keeping original sample order, modulation, tails and RNG. No release, merge, added output delay, or guard relaxation.
