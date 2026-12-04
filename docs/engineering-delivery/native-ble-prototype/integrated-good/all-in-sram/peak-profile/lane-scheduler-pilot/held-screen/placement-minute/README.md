# Lane placement still changes audio timing with identical per-preset MIDI

Matched Pro radio-off software placement test, 60 seconds active, same **single** sealed control package (measured mix pilot disabled), rebased loader and controller configuration, protected SRAM layout, exact independent DMA start and period. Both full 256-event schedules were dispatched, and loaded preset indices and final bend/damper bytes read back as interchanged. The mirrored arm swaps MIDI channel nibbles but does not change timestamps, event order or data for each preset. Both arms have the same valid output buffer and exact protected copy, full Delay, unchanged NOR and no execution lease.

| Bass A / Bass B | Tape | Peak | Failed active refills / 5,170 | XRUN | Guard |
|---|---|---:|---:|---:|---:|
| #867 / #900 | Original | 13.010 ms | 4,922 | 2,473 | 1 |
| #900 / #867 | Mirrored to preserve each preset's input | 12.707 ms | 4,530 | 2,299 | 1 |

The mirrored placement is 0.303 ms faster with 392 fewer independently failed active refills in this workload/history. Each 15-second bin improves (95/95/94/108 fewer). Both arm on tick 1,494,828,117. Terminal plans are mask 10 in both, assigning Bass B and 808 to core 1. This is terminal-only for the minute, not a proof of every callback's route and not causal attribution of individual failed edges. The older held observer watched all logged routes in its own 4.7–8.5 s window; it is a separate measurement. The test isolates placement from per-preset gesture differences, not lane roles, explicit mix order, or parallel dependencies; those are precisely what the placement changes. No reliance on comparing impaired audio outputs as full-equivalence proof.

The other performance history (swap which preset gets original A's gestures) is a separate possible comparison. Neither playback placement passes 10.809 ms/zero guard, XRUN and independent misses. Do not prescribe a preferred placement or reinstate the rejected mix estimator. Use a matched callback trace to cut work shared by both placements and require both pass.

[Full scores and state](placement-compare.json). Reproduce with the [mirrored tape and run procedure](../README.md) and [sealed control](../../sealed-idle/README.md), then run `compare-placement.py MEASURE_ROOT CONTROL_EXACT_PATCHED_SRAM`. No physical writes or release claim.
