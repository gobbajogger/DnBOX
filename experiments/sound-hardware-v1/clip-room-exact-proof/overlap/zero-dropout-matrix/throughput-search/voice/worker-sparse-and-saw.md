# Sparse worker snapshot and exact saw endpoint

Two independent source patches applied directly to the same full-cycle-sine comparator (no overlap variants, no other synth tuning). Both maintain all controls, FX and strict Pro 360 MHz qualification settings. The dry fixture uses Synth One INIT with six held notes and both programmed kits playing. The separate authored static-wet fixture uses factory #281 JEC Atmosquare Lead 2 with actual Delay and Room target/tail validation and admits the exact voice worker.

* Sparse worker snapshot retains the complete shared struct and offsets. It publishes the first 840 bytes of parameters/LFO/mono prefix and the five owned voices (840 bytes). Current zero-noise, polyphonic eligibility and fixed voice routes allow dropping the copied voice 0 and tail metadata/effects. No pool allocation changes. If combined with separately implemented modulated worker, also copy the private LFO coefficient outside that prefix.
* Saw endpoint only applies when both morph values are exactly 1 and BLEP is off. It preserves the original pulse ±1, subtract, add and Q32 increment, not just the mathematical saw. It avoids resolving generic shape blend branches and position conversion in that route. All 83,886,081 reachable rounded phase values were compared by executing the actual extracted C leaves. Hosts also compared 8,573,419 PCM frames and complete state across all 694 factory programs + INIT for each candidate, including simulated worker abort/retry.

| Variant | Dry peak µs | Dry completed halves | Dry stale/late | Static wet peak µs | Wet completed halves | Wet stale/late | XIP remaining |
|---|---:|---:|---:|---:|---:|---:|---:|
| Comparator | 15,430 | 341 | 49/50 | 16,093 | 337 | 49/49 | 4,372 B |
| Sparse snapshot | 15,394 | 341 | 49/50 | 15,987 | 337 | 49/49 | 4,404 B |
| Exact no-BLEP saw endpoint | 16,125 | 340 | 49/50 | 16,654 | 337 | 49/49 | 4,180 B |
 
Sparse also passed the full host matrix with uncopied fields poisoned before every submission. Sparse rendered the same exact PCM bytes as its comparator in both scenes (233,823 stereo frames each). Peak gains were secondary; no dropout removal. Saw endpoint regressed peak in both workloads and changed the mixed PCM hash under underruns, with no improvement in stale/late counts. Reject the latter despite host exactness. All preserve the 27,392 B pool margin and 8,192 B reserve. No release or push.
