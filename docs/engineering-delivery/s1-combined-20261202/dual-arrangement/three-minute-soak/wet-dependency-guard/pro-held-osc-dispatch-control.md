# Pro held #867 / #900: isolate the oscillator dispatch change

A common path for cached nonnegative even oscillator tags avoids the repeated band-limited admission chain and falls into the same plain waveform math. The path keeps the original per-voice phase arithmetic and leaves all odd/negative tags, true edge checks and fallback math unchanged. A separate cold envelope edge placement change made the native layout fit. Compare the dispatch change against that placement-only build, not against the older faster baseline.

| 60 s paired fixture | Wet parent | Placement only | Placement + dispatch |
| --- | ---: | ---: | ---: |
| Peak | 12.346 ms | 13.243 ms | 13.375 ms |
| Independent missed refills, 5,170 active | 2,221 | 5,145 | 5,072 |
| Firmware XRUN | 1,127 | 2,579 | 2,547 |
| Guard | 1 | 1 | 1 |
| Misses per 15 s window | 549/569/536/567 | 1282/1288/1290/1285 | 1257/1275/1273/1267 |

Early dispatch reduces 73 misses (1.42%) versus its placement control, improves every window and worsens peak by 132 µs. Both newer builds enumerate USB at 591 ms; their first DMA epoch differs by only 6.3 µs. The wet parent's epoch occurs substantially later. This difference is observed, not a proven regression cause. No route timing cause or end-to-end native PCM equality is established. The wet parent remains the best measured branch. No promotion.

The native dispatch-only and paired-body versions were host bit-exact but exceeded the audio RAM/delay layout, and the paired body exceeded app flash by 308 B. The combined version is host PCM/state exact over the 906 patches and directed cases. Pro native link leaves 360 B app XIP and 688 B above pool reserve. Both complete native traces independently rescored using actual ELF buffer geometry, full closure and RAM hashes. The only expected stderr was the final in-memory NOR save warning after unchanged NOR and zero emulated erase/program operations.

- Placement-only report: `f9bdb711acdc97e4a4a73295262da17a103893927d078aca9d1cf136e6a1b013`; DMA `16668e869498cffa8690e03265b5370636153f369aac02ddff97393b25b8a23e`
- Placement + dispatch report: `0213fa74879d43d5be10586599c2e27fe05a0611f843a5b352923b205bdb4868`; DMA `02bc1f7deb812884d042b15dfd0fb7bff268d408d8e0532691e7a08e9b8fbc3e`
- Combined ELF: `5a64231be6d686270f9fab4360ccd3481c3fbfd0212ebedcd227d7e4b18b0f78`
- Combined package: `0f17fe7e1c34100a2d22daa4f29cbb0545955731d420f290eeb91db7756b7eba`

Next: locate the actual combined peak, then compare matched callback work with the placement control to see whether the branch layout penalized band-limited voices or merely exposed a different worst callback. Retain the measured experiment; do not enable it for release.
