# Archived oscillator optimization, corrected emulator

Pro, pinned 8.5-second normalized #657/#900 project in both Bass orders. Both images come from `313404e9a8bc0fc3f62d8a0bd7da49c1cf2807d2`, using the same flags plus only `DNBOX_DIAG_S1_K0_SHARED_QUIET=1` and the archived [10-line opt-in patch](../fused-quiet.patch). The old stock controller package is identical. In each order the stock and fused runs used the exact same serialized project, input tape and corrected strict emulator `4e27cbd65e6b5643f7f25978fa6b8e263f7d037e72cca3465dd5e52205eeaa13`. This is a separate experiment from the cold oscillator leaf. No default changed.

The admission check observed six distinct held roots per lane, both nonzero wet returns, 11 active tracks per drum kit and nonzero BREAK. First unguarded matched render boundary is musical frame 185344 in all four captures; guard applies later. The values in the first two columns are for the same logical callback, not the peak taken at arbitrary frames.

| Bass order | First full refill, ms | Peak, ms | Independent missed halves | Firmware late | Guard |
| --- | ---: | ---: | ---: | ---: | ---: |
| #657/#900 | 13.497 → 12.780 | 14.033 → 12.780 | 309 → 304 | 155 → 153 | 1 → 1 |
| #900/#657 | 14.083 → 13.153 | 14.083 → 13.277 | 309 → 305 | 155 → 153 | 1 → 1 |

The first full refill miss at edge 363 still had only 2,048/4,096 bytes ready in all four runs. Exact lateness on that callback falls 1,892.984 → 1,175.757 µs and 2,478.858 → 1,548.717 µs. The forward order recovered edges 501, 558, 562, 601, 622. The reverse recovered 597–600. All nine changes restored full coverage; neither order added a failed edge. There are 669 scored halves per arm.

The first PCM differences occur at captured half ordinals 503 and 599 (one-based), after each original capture had already missed refills and after the first differing recovered flip. Neither complete capture is byte-identical. This establishes the ordering of the differences, not inaudibility or universal native sound parity. The architectural guard arithmetic independently re-passed 52.1 million host comparisons. Fused Pro fits with 1,960 B app XIP margin and 8,880 B pool margin.

[Matched timing](bank-fused-peer-reference-comparison.jsonl) · [Changed physical refills and PCM chronology](bank-fused-peer-pcm-edge-receipt.jsonl) · [Fixed capture scorer](score-bank-fused-reference.py). The stricter historical #867/#900 case is being retested separately where the oscillator shortcut is not expected to help; it previously had added misses on the old emulator. Neither load is close enough to treat this as a release pass: the 10.809 ms target, zero missed refills and zero guard remain unchanged. No device verified.
