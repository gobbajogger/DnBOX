# Room + grouping: margin-sensitive #900 + Chicago replay

Matched mixed load on the current legacy-controller XIP-fallback control and grouped image, both with Room tiles and the same fit placement. Natural mask 0x03; no forced synth route. The combined build improves peak **11.916 → 11.709 ms**, independent misses **22 → 6 / 466**, and firmware XRUNs **11 → 3**. Guard remains 1 in both. Source grouping stays in the shared test candidate.

Recorded PCM is identical for the first 284,672 bytes. Physical half 140 first differs, after control's first incomplete refill at edge 138. The candidate's first miss is 169. The two arms booted at different ticks, so this is not a same-edge causality claim or isolated DSP audibility proof. Coupled with the host exact cheque, this explains why rejecting solely from the whole-capture hash would miss a useful gain. The 10.809 ms/zero-dropout release target is not met.

The strict natural-route stock-stack one-minute paired replay (256 MIDI commands and same musical fixture) is now running. Scripts and hashes are checkpoints, not a release.
