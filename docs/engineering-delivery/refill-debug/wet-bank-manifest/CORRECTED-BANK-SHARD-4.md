# Corrected strict bank discovery: shard 4

This series uses the corrected emulator SHA-256 `4e27cbd65e6b5643f7f25978fa6b8e263f7d037e72cca3465dd5e52205eeaa13`, exact model-specific stock images and linked ELF maps, original controller and production fixtures. Results in the older runner series are kept, not mixed with this one. Each branch runs a complete 8.5-second guest with independent contiguous DMA evidence and no flash changes.

| Model | Bass A / B | Verified unguarded full load | First full refill | Peak | Independent failed half-buffers |
|---|---|---|---:|---:|---:|
| Elite | #17 / #346 | yes | 12.682 ms | 12.682 ms | 186/670 |
| Elite | #346 / #17 | yes | 12.464 ms | 12.489 ms | 219/670 |
| Pro | #678 / #190 | no | — | 12.423 ms | 249/669 |
| Pro | #190 / #678 | no | — | 13.326 ms | 300/669 |
| Elite | #678 / #190 | no | — | 12.425 ms | 251/669 |
| Elite | #190 / #678 | no | — | 13.323 ms | 301/669 |

The two admitted Elite runs match logical frame 185344 and start/end lane state after relabeling the swapped lanes. They verify six sounding voices and both wet returns on each lane before guard applies. The reverse first full refill is 218 µs quicker but ultimately has 33 more independent failed half-buffers. Neither order passes; the first full refill is incomplete, and guard eventually applies. This is not a comparison to the older-runner Pro result.

The four #678/#190 rows are deliberately **not counted**. Both lanes have six sounding roots at 185344 before guard, but #678 has an all-zero wet return pair in that witness. The first fully wet observation of both lanes is the next buffer, 185856, with guard already applied. An earlier one-note warm-up on a separately named fixture is one possible follow-up; it would keep the late five-note pressure, exact audio-path checks and all strict acceptance gates. Retain these rows, including genuine DMA failures, regardless.

[Machine-readable order comparison](corrected-bank-shard4-comparison.jsonl) and [resumable workflow](RESUMABLE-WET-SHARDS.md). Verified Elite receipts: [#17/#346](proof-strict-peer-screen-elite-17-346.json), [reverse](proof-strict-peer-screen-elite-346-17.json). Excluded load receipts: [Pro forward](proof-strict-peer-screen-pro-678-190.json), [Pro reverse](proof-strict-peer-screen-pro-190-678.json), [Elite forward](proof-strict-peer-screen-elite-678-190.json), [Elite reverse](proof-strict-peer-screen-elite-190-678.json). No all-bank, hardware, or release claim.
