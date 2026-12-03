# Pro authored #35/#38: isolate the release-cache check

Exact one-minute authored tape as the [baseline](pro-35-38-authored-one-minute.md). This narrows the fast-path change: restore the original held-voice source and test cache admission only inside the outlined settled-release function. Host parity passed on the bank and directed controls, after normalizing only intentional span-cache state. Native LTO may still change layout. This is a timing comparison, not native PCM parity or a promoted build.

| Variant | Peak | Active missed refills | Four 15 s windows | XRUN | Guard |
|---|---:|---:|---|---:|---:|
| Original | 12.525 ms | 1,040/5,170 | 272 / 276 / 256 / 236 | 523 | 1 |
| Fallback placement only | 12.509 ms | 1,048/5,170 | 214 / 324 / 263 / 247 | 527 | 1 |
| Shared held/release-cache branch | 12.494 ms | 858/5,170 | 197 / 224 / 249 / 188 | 436 | 1 |
| Release-only check | 12.582 ms | 952/5,170 | 213 / 272 / 246 / 221 | 480 | 1 |

The narrower path recovered 88 misses relative to original and improved every window, but gave back 94 misses compared with the shared branch; peak worsened. Guard still fires. Strict native emulator, full verified wet arrangement and both authored arps; exact stimulus, independently scored DMA, unchanged virtual NOR, zero guest writes. The held #867/#900 tape is queued for the narrower candidate, behind the independent 808 transfer diagnostic.

- Report: `79c562c4d19f3927e26575a4765fcdd2cc43f47911feeb28bb9e85b02c3cfea0`
- DMA: `f225fec71e7fb0558070de792aea7fd877ed1e7456e0a8c09d425ba69b6f6197`
- RAM: `bcd699d5752ac8d45dc7dad0715f6e75a41be7878178c45c3231a8e33b3f3878`
- ELF: `f98a0f15d3df05fbb5e95da2dc614a76141a6306048a54b4b511b1380464e1a1`

## 808 lane evidence and active diagnostic

On the original pinned image the compact exact observer counts 256 low-tom state stores and zero middle-tom stores in clean job 2279; in late job 2285 it counts 256 of each. Both run 256 frames with mask `0x0B`, and the counts reconcile to actual tom tick visits. Thus low tom work is present in both; middle tom is extra in the late case. Neither showed proof of spare time before Bass A must mix; a transferred prefix has to advance B more than it delays A. No same-edge causation or wall-time benefit is assumed.

The separate Pro diagnostic transfers only the ordered BD/SD/low-tom prefix and only for 256-frame, naturally selected mask `0x0B` work with both toms already active, without triggering mode 2's special early B. Core 1 waits for the prefix before touching 808 scratch and state, still renders and mixes its remaining lanes in order, and preserves the original 808 cost estimate. Exact host comparison passed 23,280 blocks (2,598,022 frames, four buses and full drum state); reversed order fails. The valid Pro candidate links with 568 B of app flash free and 688 B above pool reserve. One-minute original authored replay is running; terminal evidence will require that the new branch actually executed. Cross-core failure during the residual render is not qualified, regardless of timing.

- Clean/late lane snapshots: `65a3481a492124588cfd696efd1c489d16acb13b5d71435f1967c20f368b2850` / `7ea46c9d7c6f0a6dcc386550af73d47763c62cfd961da0f0887f71ef05524da6`
- 808 diagnostic ELF: `00ff181ae56c984bf20141dccb0cfacbc2a1988887d88b719a217bc3dda27ca2`
