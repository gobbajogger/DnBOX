# Cost exact duplicate admission and publication before changing routing

The clean single #827 + Chicago arrangement with both kits on the peer
left only 149 µs Elite and 159 µs Pro at its own slowest refill. That is
a planning shelf, not a promised margin for the duplicate case. Compare
candidate state machinery in isolation before writing a firmware route.

Native Pi32 r3, strict calibrated 360 MHz fm1-live, free-running 24 MHz
Timer4. Three consecutive packet lengths match the worst twin geometry:
184/72/256. Each performs an exact pre-state comparison including 4252 B
of independently backed Room and delay, then publishes the pointer-safe
post-state and two PCM planes. Probe startup includes its own cold-cache
costs, not necessarily those of the integrated copied-code path.

| Isolated operation | Three comparisons and copies | If one interior comparison can be omitted |
| --- | ---: | ---: |
| Byte comparator from firmware libc; full arena | 626.250 µs | 452.792 µs |
| Aligned exact word comparator; full arena | 212.583 µs | 177.292 µs |
| Word comparator; hypothetical zero arena copy | 173.375 µs | 138.083 µs |
| Word comparator; bounded Room and delay ring copy | 196.333 µs | 161.000 µs |

The two-comparison column subtracts only the measured interior 72-frame
comparison; it does not model a working certificate. All tests reported
zero failures (14 for full/diagnostic floor, 17 for partial synthetic
ring writes). Word admission handles nonaligned/tail bytes; a zero OR
fold requires every compared word to match. No hash is an equality proof.

Actual Pro #827+#827 observer: all four outgoing PCM, DMA, RAM, NOR files
match ordinary execution. Across the 184/72/256 peak spans, A updates
349/319/348 normalized DSP words, 120/86/169 Room words, and 6/3/6 delay
words between backend entry and dry completion. The independent storage
is not a cost-free alias. Counts include unchanged words within a
future bounded copy if necessary. The bounded test simulates writes
one frame at a time and uses pre-render cursors to copy only committed
Room blocks plus exponents, entire staged Room ring, and actual short
delay write ranges; includes wrap cases. It is not a real DSP rollout.

A fresh engine_render setup occurs at the final 256 and can apply MIDI,
keys, presets and motion. Within 184+72, only carry an exact successful
publication proof if an audit establishes no note, automation, patch or
other DSP mutator ran. ARP off alone does not exclude a pending ARP note
release or stale timers; recorder cancellation precedes admission.
Exclude delay retime, mono transition and repartition before attempting
partial publication, and check geometry instead of trusting requested
preset. No current path fits the worst-control shelf *with* added
scheduling and mixing, even if one interior proof could be carried.
Do not activate it or change fallback. This does not rule out other
schedules that overlap or remove additional work.

Reproduce: use grouped compiler flags, probe CRT and linker, previous
pair-state.h, and firmware/src/libc.c prefix through memcmp compiled
at -Os. Test PAIR_FAST=0 and 1 on budget.c; partial.c uses the no-arena
publisher plus arena-window.h. floor-pair-state.h is deliberately missing
the backing copy and is diagnostic-only. Export .text, prepend 0x120
zero bytes for the raw XIP mapping, run strict fm1-live at 360 MHz using
--bin, --entry 0x02000120, --shot 100 and declared FM1_DUMPRAM.
Read words 51–56 at 0x01c10000. The older instruction-interpreter
numbers in timer-receipts.txt are smoke only; do not compare them with
a full calibrated arrangement.

For the passive dirty trace use the previous exact retained grouped
Pro #827+#827 binary, pair-entry observer and stage words, set
FM1_DNBOX_PAIR_ENTRY=1 and FM1_DNBOX_PAIR_DIRTY=1 with the patch in
this folder. Compare all four outputs before trusting the trace.

A separate exact branch-per-word compare unrolled in groups of 4/8/16
gets partial publication down to 182.750/168.667/165.750 µs for the
three-comparison case. Hypothetically avoiding the middle compare
gives 151.667/142.042/141.208 µs; keep the smaller 8-word result as the
reference (168 B comparator vs 264 B at 16 words; same 17/17 checks).
Skipping 600 B of already equal, immutable backend target parameters
during the synthetic partial copy gives 167.292 µs and 140.667 µs
with the same hypothetical skip. The measurements are isolated, before
actual state authorization, fallback/worker synchronization, twin
mixing, or memory fit. Even 140.667 µs leaves only 8.333 µs Elite
on the worst single control, so don't infer release viability.
