# First new #867/#900 miss after restoring the K0 quiet shortcut

Both observer runs pass SRAM admission and match their unobserved arm's raw DMA, PCM, RAM, staged package and virtual NOR. The first newly failed physical ID in the broad quiet prototype is **739**. The preceding bank fingerprint matches, as do host input tape, worker mask 10, job order, and 256-frame job geometry. The observer saw no positive band-limited kind-0 inputs in the checked window. Exact logical state equality is not assumed.

| At the selected refill | Current control | Broad quiet prototype |
| --- | ---: | ---: |
| Non-peer synth elapsed | 3.779 ms | 3.925 ms |
| Peer synth elapsed | 3.942 ms | 3.979 ms |
| Peer synth ready before bank flip | 599.755 µs | 479.388 µs |
| Time from last valid write to flip | 67.336 µs | incomplete |
| Valid bytes on activation | 4,096 | 2,048 |

The peer was ready **120.367 µs later** relative to its own flip, more than the control's 67 µs finish margin. The last mix/write could not keep up. This shows a real timing failure, not a changed K0 calculation or an independent-scorer artifact. The job elapsed times do not establish how much delay comes from compiler-emitted checks, code placement, or other scheduling interactions. [Witness](e739-causal-compare.json).

| Candidate | Dual #827, old tape (control 14.720 ms / 352) | #867/#900 (control 12.713 ms / 269) |
| --- | ---: | ---: |
| [One-edge cold-only](cold-k0-quiet.patch) | 14.594 ms / 351 | 12.737 ms / **281** |
| [Quiet check behind the existing band-limited fallback](fallback-only-k0-quiet.patch) | 13.346 ms / 344 | 12.802 ms / **302** |

All arms retained SRAM execution. Cold-only keeps the generic renderer and job native bytes and entry addresses identical, but changes the cold helper and downstream image layout. Unchanged hot caller bytes alone are not enough to certify an unchanged schedule. Both versions stay off. The exact cold *blend* improvement already in the shared profile is a different change and remains. [Matched measurements](quiet-path-narrowed-tests.json).

To retain the large K0 gain without taxing unrelated presets, investigate selecting a separate specialized route once per eligible span, leaving ordinary execution intact. That needs a verified flash/SRAM budget and closure audit; no reserves or guards are waived.

## Split the lost margin into late launch and extra render work

These measurements re-analyze the saved exact observer pair; they are not a new replay on the stock memory split. All offsets are measured relative to each arm's own scheduled DMA flip, in microseconds.

| Matching job number in the traced window | Start later | Extra elapsed work | Finish later |
| --- | ---: | ---: | ---: |
| 0, core 0 | 75.810 | −3.564 | 72.247 |
| 1, core 1 | 77.748 | +1.970 | 79.718 |
| 2, core 0 synth | 72.247 | +145.236 | 217.482 |
| 3, core 1 synth (the last job needed at the join) | 84.166 | +36.201 | 120.367 |
| 4, core 0 | 217.482 | −3.669 | 213.814 |

The peer starts late before the synth work, and running the peer synth also takes longer. Measured flash stall increase in the peer synth is 1.667 µs; core 0 synth flash stall delta is zero. This does not isolate a scheduler defect or isolate where the initial 76–78 µs deficit enters. For the next probe, trace callback-ready → dispatch → peer-start → peer-ready → first/last buffer writes. Pair observations by musical frame and starting state, not just DMA sequence. Separate matching work from later misses after state or render order has already diverged.

Score audible output continuity first, peak refill time second, and missed-refill count third as a diagnostic; report guard interventions and independently witnessed failures separately. A failed DMA deadline is evidence of missed work, not one counted audible dropout. Do not infer the sound from the count. The existing strict release gate is unchanged.
