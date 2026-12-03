# Matched Pro 808 cymbal optimization removal test

This compares the existing HP1 recurrence-cache implementation with a three-hunk removal on the same tag33 + outlined linear reverb + compact meter configuration. The filter remains active. Strict native Pro emulation at 360 MHz, 8.5 seconds; both mixed wet preset pairs had six held voices per lane, both synth effects, eleven hits per kit, and five BREAK loops. Scoring and workload checks are in the receipt. Input, project and normalized cadence match; the virtual NOR was unchanged. Neither build qualifies for release.

| Presets | Peak on → removed | XRUNs on → removed | Failed DMA edges on → removed |
|---|---:|---:|---:|
| #657 + #900 | 12.106 → 12.147 ms | 50 → 53 | 98 → 105 of 669 |
| #867 + #900 | 12.140 → 12.236 ms | 44 → 55 | 87 → 109 of 669 |

Both runs with and without the optimization activated guard once. Removing the optimization worsens both workloads. Physical edge sets shift; the counts do not establish callback-by-callback or full-PCM equality. Keep HP1 in the diagnostic stack; this result does not promote a build.
