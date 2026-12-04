# S1 release multiply: matched authored Pro comparison

**Isolated opt-in candidate. Not enabled or release qualified.** On a settled release span, the two envelope steps can be multiplication-only when the current and previous gates are exact +0, poles and levels meet the nonnegative finite checks, and the sustain smoother remains finite. Noneligible inputs keep the original recurrence. Signed-zero mutation reproduces an actual mismatch when the sign guard is removed. The change does not alter time constants, smoothing cadence, tail lengths or latency.

## Input and fit

- Rebuilt stock source `313404e9a8bc0fc3f62d8a0bd7da49c1cf2807d2`, vendor JieLi 20260730.1 / AC79 V1.2.14: exact ELF `78d78c273765823e4708ab6aa0a609685f69da1f091dc0ecd9fb146296e5dbf8` and package `9ef4baa18538eaf496dc64e21c7263c4fd6a2130df2b87890dc02a0e0b99e956`. Unchanged legacy controller, factory pack and BREAKs.
- Candidate changes only the reviewed release patch `5dd5f04ac2c7d13317d90dfee1364a05fe0fe0e9d6023fdef6dd4110acdae91c` and enables `DNBOX_S1_RELEASE_MUL=1`. ELF `3f479213dd604cd419dc5c6e8e66eac2bb57e21dc29a7b2c2b5cf2fe0db668ce`, package `c6c226bbe6cf8dcd45ce9b88c9183ad3de310aa2b17c152f3a37282c0cb01e6e`. 1,592 B XIP free; ordinary SRAM 99,520 / 99,840 and pool unchanged.
- The host verifier was rebuilt and rerun with strict FP and UBSan. Synchronous and staggered tests across 906 factory streams, with live AS/FS changes and signed-zero boundaries, matched tested PCM, all voice bytes and selected arena state. Unchanged PCM digest `a68c3ebced203684`, voice `b2749fb2c4da1580`, arena/LFO/RNG `f7d518fcd4873cc0`. 14,207,150 host voice-sample admissions; 14,161,669 saw a changed next binary32 AS or FS smoother value. These counts are not native admissions.
- Rebuilt public strict runner, SHA `9a79acc435f7d9ed1f7d10c2795aacbda4c3955406b8e94c95ee85ce0dea9506`, with opt-in copied-engine PC witness; distinct from earlier private runner. The public DMA test suite passed all 10. Observer A/A stock forward: PCM, DMA JSONL, terminal RAM, immutable NOR and package byte-identical. Every scored arm admitted live SRAM S1 entry, twelve identical USB notes within its placement, and unchanged staged NOR. Keep historical timings from the prior runner separate.

## 5.900-second authored Pro replay

Both projects use the production serializer and exact installed factory settings. Compare each placement against its own baseline, not against the other placement. 445 scored flips each.

| Authored order | Peak stock → candidate | Independent failed refills | Firmware XRUN | Guard |
|---|---:|---:|---:|---:|
| #35 / #38 | 11.760 → 11.539 ms | 2 → 0 | 1 → 0 | 1 → 1 |
| #38 / #35 | 11.748 → 11.510 ms | 2 → 0 | 1 → 0 | 1 → 1 |

Both candidate arms recover e432 and e433, with no newly failing physical IDs. PCM is identical through half 433, then differs after the changed refill history. This does not prove native DSP state parity after the earlier stock underrun. Candidate arms start DMA 8.024 µs later than their controls. The result is a whole-run improvement, not an isolated same-tick measurement of the release branch. Neither arm meets 10.809 ms or the no-guard requirement. No device write or Nightly change.

## Sustained six-voice Pro contrast

The 4.580-second native tests hold six voices per lane. They use the same factory backing and match stock and candidate within each placement. The reverse is the historical independently serialized swap, not an exact cross-placement project/control mirror. All four executions used the rebuilt paired runner and active SRAM; every per-placement PCM byte and failed physical ID matched, with a candidate DMA phase shift of +11.357 µs. 331 scored flips each.

| Sustained order | Peak stock → candidate | Missed refills | XRUN | Guard |
|---|---:|---:|---:|---:|
| #867 / #900 | 12.363 → 12.391 ms | 12 → 12 | 6 → 6 | 1 → 1 |
| #900 / #867 | 11.996 → 12.070 ms | 8 → 8 | 4 → 4 | 1 → 1 |

This is no refill or PCM regression in the observed held window, but the peak increases by 28 and 74 µs, so do not credit a universal speedup or default-enable the candidate. A short phase-matched check should separate any added hot branch or upfront span-admission work from layout and DMA timing. In particular, the test does not establish that the old and new branches consume identical runtime service in a no-release span.
