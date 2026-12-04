# Heavy-bank pair #826/#419 and the after-guard S1 critical path

## Forced-wet bank pair 4 on the rebuilt strict reference

| Board | Bass A/B | First full-wet callback | Peak | Independent misses |
|---|---|---:|---:|---:|
| Pro | #826/#419 | 12.618 ms | 12.965 ms | 309 |
| Pro | #419/#826 | 13.743 ms | 13.743 ms | 309 |
| Elite | #826/#419 | 12.623 ms | 12.969 ms | 309 |
| Elite | #419/#826 | 13.748 ms | 13.748 ms | 309 |

Both presets reached six voices and actual Delay and Room returns in both orders before guard, at frame 185344/flip 363, in the matched full drum/BREAK fixture. Both models repeated the 1.125 ms first-callback difference when lanes were swapped. Each arm still first missed flip 363 with 2,048/4,096 bytes ready, counted 155 firmware-late callbacks, and used guard later. This is coverage, not a realtime pass. The cumulative rebuilt-stock discovery count is 13 distinct presets in both positions on Pro and six on Elite, not all 906.

Proofs: [Pro forward](proof-bank-rebuilt-pro-826-419.json), [Pro reverse](proof-bank-rebuilt-pro-419-826.json), [Elite forward](proof-bank-rebuilt-elite-826-419.json), [Elite reverse](proof-bank-rebuilt-elite-419-826.json). Runner `673ae8f6264f9d69b9b60994ed51a9a55cb48640b722b1e0e01798d9ce079f7e`.

## Cost of a newly missed #891/#317 buffer at the same musical frame

The [frame join](K2-DUAL-LEAVES-AND-REFILL-SHIFTS.md) identified musical frame 189440 on Pro. Separate passive opcode and mailbox captures matched their own stock/K2 references on all 412 captured PCM halves, 409 raw DMA edges, and the first 783/803 callback lines respectively, beyond the target in both. Later timing at the 5.5 s diagnostic cutoff is outside scope.

- Both variants perform 16-, 240-, and 256-frame spans and publish the same route mask 10 and the same observed dispatch records. No evidence here of the route changing.
- K2 removes 39,822 instructions and 264.799 µs of modeled cost from #317's generic voice work on C1. C0's #891 generic work is unchanged; C0 wait is 251.990 µs cheaper. The measured S1 wrapper and 808 instruction counts do not change. These simultaneous modeled costs cannot be added as independent wall-time savings.
- The final peer completion anchor moves from 11.732 to 11.499 ms after callback start, already above 10.809 ms before the callback returns. Total callback time is 12.281 → 12.047 ms; the physical deadline is still missed by about 443 µs, and the strict engineering target by about 1.238 ms. Peer timestamps are parent slice anchors, not instrumented hardware writes.

[Stage receipt](e374-stage-receipt.jsonl) · [Opcode receipt](e374-op-receipt.jsonl). This isolates the oscillator saving through the peer join, not a proof that all remaining time is oscillator work. No default, firmware, or hardware change in this checkpoint.
