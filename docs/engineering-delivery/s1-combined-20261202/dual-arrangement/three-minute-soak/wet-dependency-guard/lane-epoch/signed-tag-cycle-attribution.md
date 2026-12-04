# Full-callback cost attribution at the recovered refill

This narrows why the controller-matched signed-tag short screen did not carry its local recovery across the arrangement. The charged observer reverified its own exact DMA and timed MIDI prefix through e490 for each arm. The charge windows are the complete callback h440 at e488, with identical span signature [196, 60, 256] and worker mask 0x0A (C0 Bass A #867, C1 Bass B #900 with 808). The native maps are separately pinned by ELF hash. Charge reports base modeled operation time, excluding stalls and idle; it is not wall time, and PC bands are coarse.

| Modeled charge, µs | Wet C0 | Signed-tag C0 | Wet C1 | Signed-tag C1 |
|---|---:|---:|---:|---:|
| Main oscillators, inline code band | 1,341.508 | 1,139.996 | 1,171.340 | 1,174.326 |
| Outlined shape morph | 0 | 0 | 39.042 | 39.042 |
| FM code band | 599.467 | 610.133 | 599.467 | 610.133 |
| Generic voice function, total | 3,565.102 | 3,370.790 | 3,289.795 | 3,299.982 |
| Room finish | 668.112 | 668.112 | 666.990 | 666.990 |

The signed-tag change removed about 202 µs of modeled inline oscillator work on the plain lane but did not reduce it on the band-limited lane. Observable render improved by only 38.4 µs for this particular refill. Room and the C0 909 charges were unchanged; there is no evidence for additional cross-arrangement timing headroom. The shortlist is now the band-limited held tags 3 and 5, not a bigger rewrite of the plain path. Retain the plain-lane evidence while keeping the candidate off and do not force a lane placement.

Evidence: wet charged trace e473a2c56ff7edd63c91fb6d58d50a8dffe8349e659c02a118c3af21717b3f4e; signed-tag trace 73a1a4a6a9b69287ed28dbcffabc60ca1586ac85b8faec45d25f7672dbde7c9a.
