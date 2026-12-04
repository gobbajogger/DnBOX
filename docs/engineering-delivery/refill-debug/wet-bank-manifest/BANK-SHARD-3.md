# Heavy preset discovery, shard 3

Six strict 8.5-second guest replays on the pinned baseline runner and firmware. The actual fully wet callback with six sounding roots per lane and both inserts active was witnessed **before** guard applied in each replay. The project sequenced all 11 tracks of both kits, and the BREAK meter was active. NOR stayed unchanged. First full load was logical frame **185344** in every order; comparisons match the observed lane state before and after the callback after relabeling lanes. Every first full-load flip had only 2,048/4,096 bytes ready. All six eventually used guard.

| Model | Bass A / B | First full refill | Peak | Independent missed halves | Firmware late |
|---|---|---:|---:|---:|---:|
| Pro | #826 / #419 | 12.613 ms | 12.972 ms | 309/669 | 155 |
| Pro | #419 / #826 | 13.738 ms | 13.738 ms | 309/669 | 155 |
| Elite | #826 / #419 | 12.618 ms | 12.969 ms | 309/669 | 155 |
| Elite | #419 / #826 | 13.709 ms | 13.715 ms | 309/669 | 155 |
| Pro | #17 / #346 | 12.660 ms | 12.660 ms | 183/670 | 93 |
| Pro | #346 / #17 | 12.478 ms | 12.483 ms | 219/670 | 111 |

The #826/#419 order penalty is **1,125 µs Pro / 1,091 µs Elite** at the matching frame. It favors the opposite orientation of the first two newly measured pairs, not a fixed preference for whichever program occupies Bass A in the manifest. On #17/#346, the first full refill is 182 µs faster in reverse yet the run has **36 more** independently missed halves. This is why a faster first buffer or a lower maximum is not the same as reliable playback.

The #17/#346 guest arms DMA earlier and legitimately produces 672 traced flips (670 scored), while the first four arms produce 671 (669 scored). The [clock gate](bank_clock.py) computes the count from the independent measured arm tick and full shot footer; exact spacing, complete witness and only two priming flips still apply. An interrupted or shorter capture is not covered.

[Exact same-frame order comparison](bank-comparison-shard3.jsonl). Scores: [Pro #826/#419](proof-pro-826-419.json) and [reverse](proof-pro-419-826.json), [Elite #826/#419](proof-elite-826-419.json) and [reverse](proof-elite-419-826.json), [Pro #17/#346](proof-pro-17-346.json) and [reverse](proof-pro-346-17.json). The [resumable workflow](RESUMABLE-WET-SHARDS.md) resumed at the unrun row after independently rescoring stored captures; it did not replay the five already stored. Four unlike pairs/eight IDs have now been screened in both orders on both models under this pinned baseline; the fifth pair raises Pro coverage to ten distinct IDs. Elite #17/#346, the full catalog and the separate authored screen are unfinished. No firmware or release decision.
