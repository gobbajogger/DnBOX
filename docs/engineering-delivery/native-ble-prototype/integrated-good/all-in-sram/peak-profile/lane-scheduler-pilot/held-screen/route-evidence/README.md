# The measured mix pilot did not change the heavy route

For both held Pro orders, replay each complete case with passive reads of route stores and the estimator state in the emulator. Each observed arm reproduced the earlier matching unobserved arm byte for byte in the complete DMA trace, PCM, RAM, virtual NOR, and package. Timings and witnesses are unchanged by observation. Only 4.700 through 8.500 s were logged. Snapshots are taken at writes, not deduplicated into logical work units.

| Presets A/B | Control mask writes | Measured mix mask writes | Observed choice in all rows |
|---|---:|---:|---|
| #867/#900 | 444 | 441 | mask 10: 808 + Bass B on core 1 |
| #900/#867 | 451 | 449 | mask 10: 808 + Bass B on core 1 |

The planner's selected mask and dispatched active mask are both 10 at every observed dispatch. The pilot measures mix costs and updates them, but it does not change placement with the measured inputs and preserved hysteresis. The short regression therefore is not evidence that moving a synth to the other core was harmful. It also does not isolate estimator overhead from changed phase or layout. Do not retry the same proxy or force a route as a default; use placement-controlled audio tests and optimize work on the existing critical path.

To reproduce, apply the [passive store observer](passive-stage-observer.patch) to the calibrated emulator sources after its public DMA witness, and change the observation window from 4300..=4500 to 4700..=8500. Compile the observer executable as fm1-live-route-observer in the lab. Run route-held against the same four sealed fixture arms and compare all five receipt file hashes with the unobserved held runs before accepting route counts. [Receipt and counts](route-summary.json)
