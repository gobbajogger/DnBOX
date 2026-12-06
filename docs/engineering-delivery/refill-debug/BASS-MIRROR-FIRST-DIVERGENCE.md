# Bass A/B: first divergent refill in a controlled mirror

The two earlier one-minute program-order fixtures reused identical channel-addressed events, which assigned different modulation and retrigger histories to each preset. Their aggregate failure counts are not placement-only evidence. This separate short case mirrors program, ARP, pattern, mixer and event state through the production project loader and serializer while retaining per-preset event ordering and note sequence. Both Pro arms use the exact vendor/legacy ELF in [the minute bridge](VENDOR-LEGACY-MINUTE-BRIDGE.md); no scheduler or DSP change.

The observer is byte-identical to its own unobserved control in PCM, DMA and final RAM in each order. Actual accepted note histories align. The independent snapshot comparer found zero mismatches at 46 shared render-block starts in canonical active backend fields and complete captured ARP/insert state for both presets. Runtime mixer glides were not captured in these snapshots; persisted mixer rows match. Core-1 global timestamps are slice-clock values; service time is separate.

First differing pass/fail edge, 324, for the matched block starting at cumulative rendered frame 164096:

| Order | Bank bytes ready at physical flip | Final ready relative to scheduled flip |
|---|---:|---:|
| #867 A / #900 B | 2,048 / 4,096 | 98.052 µs late |
| #900 A / #867 B | 4,096 / 4,096 | 165.373 µs early |

The forward worker finishes #900 last after its 808 work. Both orders kept the same assignment; the mirror puts #900 on core 0 while the peer finishes #867 earlier. This is a demonstrated placement-dependent deadline crossing, not evidence that the synth generates different work per lane. It neither proves that every earlier minute difference is due to that assignment nor validates a forced route as a fix. The next test must use this reproducible red case and the opposite order, keep mix order/audio and buffer length unchanged, improve the bad orientation without harming the other, then check longer paired scenes. No fix is enabled or qualified.
