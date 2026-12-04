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
