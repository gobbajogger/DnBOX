# First confirmed new refill miss on the unrelated #317/#891 load

Matched K2-only and gate-only for musical frame 185856→186368, physical flip 367. The passive probes match their own unprobed images, tapes, 412 audio halves and 409 raw DMA edges byte for byte; callback-prefix matches exceed 728 rows through the experiment.

Stock and K2-only write all 4,096 bytes before the flip, by 18.330 and 3.051 µs respectively. Gate-only has just 2,048 bytes available at the flip. The three callback durations are 11.593, 11.607 and 11.711 ms with matching lane signatures and applied guard. In K2-only, the callback logs its end after the flip even though the last DMA write preceded it. e368 was already missed in K2-only.

| Scoped counter | Core 0 | Core 1 |
|---|---:|---:|
| Extra generic voice instructions | 4,269 | 21,298 |
| Extra modeled generic voice cost | 64.943 µs | 87.088 µs |
| Change in cold waveform helper instruction count and modeled cost | 0 | 0 |

Mailbox job arguments and route mask **10** stay unchanged across all three subspans. Peer stage 4 arrives 42.357, 79.310 and 99.245 µs later at the three subspan boundaries, measured relative to each callback's start. Wait costs overlap the work and are not additive. The factory oscillator positions use kind 1 or 2 on this unlike pair. The probe establishes extra work in the generic path, not exact per-sample admission or the exact added instructions. The shared gate change remains off.

For comparison, forward #826/#419 gate-only e603 is a physical empty flip; the original musical frame 246272 reached e568 instead, with a complete refill and 469 µs faster callback than K2-only. Do not attribute that empty flip to a slowdown of the same callback. The newly missed #317/#891 e367 is the better regression witness.

[Opcode receipt](e367-gate-op.jsonl) · [Stage receipt](e367-gate-stage.jsonl)
