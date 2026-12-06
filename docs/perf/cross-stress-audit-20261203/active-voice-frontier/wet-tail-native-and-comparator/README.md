# Wet-tail bench and portable onset comparator (not release)

The opt-in dry-copy fusion fits Pro with XIP 728 B free (-64 B against tag33), unchanged pool margin 688 B over the 8192 B reserve and unchanged delay capacity. Strict Pro replay at 360 MHz with unchanged project, tape and relative DMA cadence. Separate physical images; do not infer causality from changed wall-clock edge IDs.

| Scene | Tag33 → copy-fusion peak | Firmware XRUNs | Independent failures | Guard |
| --- | ---: | ---: | ---: | ---: |
| Dense #656/#627 | 14.073 → 13.928 ms | 171 → 170 | 340 → 340 (3 different in each direction) | 1 → 1 |
| Hard #867/#900 | 12.367 → 12.348 ms | 83 → 85 | 167 → 167 (37 different in each direction) | 1 → 1 |
| Active light #867/#900 | 9.996 → 9.953 ms | 0 → 0 | 0 → 0 / 669 | 0 → 0 |

Light PCM and both virtual NOR/fixture checks are exact. For the ten earlier heavy musical callback starts, the new diagnostic has identical geometry and masks, but broad cross-image state fingerprints differ; the archives include relocated constant, code and delay-ring pointer values. Treat those as unmatched state, not proven DSP regressions. All ten still miss their corresponding geometry-matched deadline, and the B-publish-to-second-converter delta ranges from about -8 to +19 microseconds (including scheduling and placement), so this run does not establish a useful rescue. Preserve the experiment and measure canonical state and matched layout before attributing a win. No default or Nightly change.

A separate wet-path candidate is the existing linear global reverb (not lane-local Room). The unmodified linear path matches scalar in 24,576 exact host FX checks (PCM, delay memory and state, signed zero, all wraps, muted tails). Native inline link placed the end of the reserved delay area 84 B past the protected bound. The outline patch moves pointer and segment setup to an explicit original-address helper, preserving all state math and boundaries. The outlined candidate independently passed the same 24,576 host checks and fits Pro with 488 B app flash free and unchanged 688 B pool margin. The full native stress verdict remains separate.

The comparator folder holds the reusable fail-closed matched-onset reader, pinned tag33 adapter, and offline tests. Compare by real cursor, geometry, actual route, canonical state and each image's actual independent physical witness. A new physical failure does not automatically mean the same musical work got worse; likewise, identical totals do not permit hiding a missed physical buffer.

Outlined linear reverb's complete Pro hard replay reproduces the preliminary result, now with the full RAM output and exact own virtual flash. For #867/#900 the peak is 12.188 ms vs 12.367 ms tag33, 59 vs 83 firmware XRUNs and 114 vs 167 independently failing edges (106 recovered physical IDs, 53 different ones); guard still activates once. This is a candidate, not a logical regression verdict. PCM differs once heavy playback misses an edge. The active light qualification and more mixed/order/long tests remain separate.
