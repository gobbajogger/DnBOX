# Authored 808 tom A/B: matched misses and pinned worst callback

Six short passive traces verified each variant's exact DMA and MIDI prefix through two flips after the selected deadline. Apparent missed-refill changes by physical index are not changes to these two rendering callbacks:

| Callback | Stock | Fused | Same observed work shape |
|---|---|---|---|
| 440 | e462 partial, 11.737 ms, 133 µs late | e459 partial, 11.743 ms, 138 µs late | jobs 1966/1968/1970, spans 196/60/256, mask 0x0B |
| 450 | e473 partial, 11.921 ms, 317 µs late | e470 partial, 11.836 ms, 232 µs late | jobs 2017/2019/2021, spans 256/112/144, mask 0x0B |

Each listed refill covered 2,048 / 4,096 bytes. Fused e462 reports a different, completed callback. This is ordinal/job and span alignment, not identical DSP state. It corrects the interpretation of these cases, not the aggregate failure gate or all other differing indices.

A full authored replay with an observer that extends only the stage-watch time range reproduced **every DMA witness byte, the full PCM hash and the complete MIDI dispatch** of the uninstrumented fused result. The 12.700 ms peak first publishes at emulator time **62,999.939 ms**, 1.101 ms after DMA e5367 (62,998.838 ms). This disproves attribution of the terminal peak to the two early events. Both early observer windows already had 12.486 ms stock versus 12.442 ms fused as their running peaks. There is a later regression to explain.

Peak receipt SHA-256 `e05141b37cf351185d2131aba6313188527ddb034fecc191d39835af5c9e23e4`; observer binary `fbea6c5c13c8a4d1ba0451c69e2e6560c20dba453c9e97cf8137d7cf7c15539a`. No physical or release claim. Next: capture worker/stage and renderer identifiers around the actual late peak and locate the matching stock render, then identify what changed before altering the algorithm.
