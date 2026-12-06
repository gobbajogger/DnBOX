# Reject paired phaser math and permanent 808 tom placement

Both experiments are opt-in. No changes to the timing gate, delay memory, guard semantics, polyphony, samples, parameter ranges, or device firmware.

**Phaser.** Pair the two original independent rounded Horner chains on the already-proven guarded angle branch. The 906 + 13 host comparisons are exact (over 13 million actual paired calls in the full-bank run). Exact grouped scope loaded both phasers, but cross-lane reuse is not admitted: the measured phase, rates and widths differ. The existing fixed-point smoothing test already hoists phaser gain and phase-step setup in the captured held lanes. Isolated paired prototype against inline-pair Pro is 13.298 vs 12.978 ms peak, 175 vs 174 XRUNs and 348 vs 347 bad independent edges. Reject; no change to production math.

**Toms.** Only the generic 808 tom span and its per-sample body move into linker-owned pre-BLE SRAM. The unchanged startup copies the complete section; its validated execution window covers both cores. The inbound address is the linked SRAM VMA. The per-sample short call stays inside the section, while four outgoing register calls retain exactly the original delay-lease behavior (original XIP when released, the checked corresponding SRAM functions while active). Native branch/packaging checks pass, BLE boundary has 1,112 B headroom, and pool margin stays 688 B. App flash free falls to 16/24 B Elite/Pro. This is not a Bluetooth hardware test.

| Grouped #867 + #900 | Baseline → relocated peak | Firmware XRUNs | Bad independent edges of 669 |
|---|---:|---:|---:|
| Pro | 12.726 → 12.993 ms | 153 → 168 | 305 → 336 |
| Elite | 12.975 → 12.998 ms | 167 → 169 | 333 → 337 |

Both runs still invoke guard. The exact load witness confirms both lanes, both authored inserts, all drum rows and BREAK. Timing is an adaptive native replay; these results do not isolate XIP stalls at fixed routing. Reject moving these particular two functions as a deliverable and keep original grouped baseline. No actual device was touched.
