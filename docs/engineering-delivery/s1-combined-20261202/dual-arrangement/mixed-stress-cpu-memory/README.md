# Mixed-preset stress baseline: load, CPU, and memory

This is a diagnostic checkpoint, not a firmware candidate or a hardware
test. Keep the 10.809 ms ceiling, no emergency guard, zero firmware
XRUNs and zero failed independent DMA refills. Do not equate any of
these counters with each other.

## Replay design

Use the paired Pro tag33 ELF
2c05d9eeee8788c4635182b7fa840e52ba7a93e3a801a3913d1482e68a524482,
906-preset pack d5e003e878ab46d6051d6cff16be557fbdfde7fccaa9255e4217bb5ffb51fa43,
and calibrated 360 MHz strict runner
4e7f62ad54bdcacf4dbdd4d8384de1c47350565043f39f64b0640bf59ac1277b.
8.5 seconds, unchanged preset FX, full audible A/B plus 808/909 and
BREAK, all 11 rows of each drum kit exercised and five factory loops
available. Send roots 48,52,55,59,62,65 to both lanes; the fixture
specifies the phase offset and whether authored ARP is enabled.
Program numbers are one-based here. The run score needs firmware
peak/guard/XRUNs and an independent complete, cadence-checked DMA
trace; terminal RAM confirms the actual loaded programs and layers.
Do not score an incomplete capture. Held-note load verifies six
sustained voices per lane. Authored ARP load verifies fired activity
and input roots; unlike held notes, it does not, by itself, prove
peak simultaneous synthesized voices or sequence event parity.

## CPU map from separate, calibrated archived callbacks

These numbers are modeled CPU instruction charges, not the fresh
pairs' elapsed times, and do not add across cores. The measurements
exclude unsampled callers and are not savings estimates.

| Matched Pro callback | Wall peak | Voice C0/C1 | Room C0/C1 | Room+widen+lane delay C0/C1 |
| --- | ---: | ---: | ---: | ---: |
| #656+#627, DMA edge 484, guest half 400 | 13.789 ms | 3.424/4.058 ms | 0.644/0.644 ms | 0.846/1.261 ms |
| #460+#655, DMA edge 361 | 12.544 ms | 3.121/3.565 ms | 0.599/0.643 ms | 0.816/0.846 ms |

The four output artifacts (PCM, independent DMA, RAM and NOR) were
byte-identical in the archived observer A/A. Even eliminating the
larger lane's entire wet charge would not close the first callback's
2.980 ms gap. Test exact Room/Widen/Delay state traffic and work
amortization, not tail removal. Use the same logical callback to see
what happens to both synths, drums, global wet work and wait. A
one-entry phaser cache does not have broad observed eligibility:
5%/0% exact consecutive hits in prior mixed #657/#900, 0%/0% in
authored #35/#38. Exact Room recurrence and preset hits need
separate evidence, not assumed benefit from the full stage cost.

## Memory measurements and blind spots

Tag33 Pro resident .pool is 123,984/132,864 B with 8,880 B raw free and
688 B above the required 8,192 B reserve; shared workspace/audio is
9,216/9,216 B. Two resident bass states are 10,688 B total. No evidence
that two independent effects paths can use the same live ring.
The native link reported 792 B free in XIP and 99,504/99,840 B static
.data+.bss. Memory receipts distinguish linked allocation from stack
watermarks. The two measured stacks show deepest written extents over
the run, not the actual minimum SP nor what frame touched it. Core 0
user and Core 1 supervisor stack depths are not inferred from zeroed
or unmarked buffers. Next capture passive min-SP per core at peak
callbacks and independently verify unchanged timing/audio evidence.

## What coverage means

The historical Linux bank screen covered all 906 presets for onset,
held and release costs. The prior 91 native single-S1/Chicago runs
covered 54 distinct presets; 47 passed on those older images and 44
activated guard; only the two #627 runs missed DMA in that subset.
None of those establish all-906 qualification on the present image.
Similarly, 182 is the number of specified matrix rows, not scored
passes (160 short and 22 long; all six authored rows short). Do not
use the host ranking as a native ranking. For the next pass, stratify
by the actual consumed waveform/filter/modulation/FX/ARP path and
selection/process phase, and promote expensive families to both
orders on both boards, with unlike ARP, long tails, retrigger, and
concurrent controls. Only claim the exact tested matrix, not every
possible interaction, in a release.

## Matched Pro results

| A + B | Workload | Peak | Firmware XRUNs | Independent failed/scored DMA refills | Guard |
| --- | --- | ---: | ---: | ---: | ---: |
| 867 + 900 | Direct held; phase 0 | 12.367 ms | 83 | 167 / 669 | 1 |
| 900 + 867 | Direct held; phase 0 | 12.536 ms | 140 | 278 / 669 | 1 |
| 900 + 35 | Authored ARP; phase +5 ms | 12.959 ms | 130 | 260 / 668 | 1 |
| 35 + 900 | Authored ARP; phase +5 ms | 13.121 ms | 138 | 276 / 668 | 1 |

All four included both lanes' active Delay and Room, both kits and
BREAK. The firmware/inputs and cadence agree within each lane-order
pair; this is a workload comparison, not a code-change A/B. The
#867+#900 rerun hashes for PCM, RAM, independent DMA and staged NOR
match its already valid archived receipt. The rerun itself could not
finish saving an identical scratch NOR file when temp storage filled.
The other rows have complete receipts. An earlier failed partial ARP
capture is excluded. ARP load proof had six held input roots and
rendered activity for both lanes, with six terminal sounding voices
for #900 and one for #35, each order. Not a 12-voice authored workload
and not a proof of maximum simultaneous voices. All failed the release
gate. Core 1 user and Core 0 IRQ stack written extents were at least
1,648 / 2,140 B respectively in each run, within 4,352 / 7,936 B
reserved. Reproduce in a writable case folder using the historical
project builder (`project-scan`; see sibling whole-bank-cost/fixture.c),
native layout generator, and pinned stager. The replay script requires
their paths, the same pack and calibrated runner, and one case
`A-B.objects` per order; set PHASE=5 for authored rows.
