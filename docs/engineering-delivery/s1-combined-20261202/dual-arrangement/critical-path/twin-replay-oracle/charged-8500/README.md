# Matched natural baseline and emulator debit sensitivity

Same exact Room+grouped-noise native board image per model, dual #827, 12 held notes, both kits/BREAK and lane FX, original phase-zero note timing, 8.5 s, 360 MHz model. Existing route measurements are not taken from the forced both-kits route. Results give full-run peak (not selected windows), firmware underruns, independently failed edges out of 669 and guard activations.

| Board / mode | Peak | XRUN | independently failed edges | Guard |
| --- | ---: | ---: | ---: | ---: |
| Pro existing route | 12.656 ms | 107 | 212 | 1 |
| Elite existing route | 12.679 ms | 106 | 212 | 1 |
| Pro idealized twin route | 9.389 ms | 0 | 0 | 0 |
| Elite idealized twin route | 9.389 ms | 0 | 0 | 0 |
| Pro ideal route + 100 µs CPU0 debit each reused render | 9.696 ms | 0 | 0 | 0 |
| Pro ideal route + 200 µs CPU0 debit | 9.999 ms | 0 | 0 | 0 |
| Pro ideal route + 400 µs CPU0 debit | 10.611 ms | 0 | 0 | 0 |

Existing route compared with zero debit: Pro saves 3.267 ms (25.8%), Elite saves 3.290 ms (25.9%). Original phase and workload unchanged. Even 400 µs synthetic debit leaves 198 µs below the 10.809 ms bar in this Pro case. This is an experimental scheduler-time budget, **not** the real measured cost of native compare/copy or guaranteed savings. On each of 922 admitted spans, the experimental emulator holds CPU0 at the B leaf until the requested time is fully debited while letting normal peer work progress. Then the state is checked again before the immediate publication. The guest build is unchanged. No flash writes.

All four Pro oracle DAC files and the zero-cost Elite DAC were identical, with 671 complete 2,048-byte halves. Detailed DMA hashes are in strict-receipts.json. Existing Pro DMA SHA b3b4895d53208742eb0a5c9a2f62d8ed8ab49c2918a9304dd7403b631b6800d1; existing Elite DMA SHA b186fab5e96a6707c7556790d353a54380e1c9cfd21c22a34fdf64cd4592d0dc. Failed natural-route DAC is not an independent audio reference. See sibling full/shift receipts for pinned ELF and timing.

Next: same method 24 s +5 ms, native implement/fit/measure and independent clean parity, plus mixed and authored paths. No installable firmware or release.
