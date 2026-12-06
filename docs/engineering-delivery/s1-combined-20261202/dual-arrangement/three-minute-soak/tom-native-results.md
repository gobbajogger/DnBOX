# Native Pro results: coordinate-only A/B and stick relocation fault

## One-minute full-arrangement A/B

Same Pro #867/#900 project, six held voices per lane, both native wet effects, both drum kits, five BREAK loops, same 256 MIDI events and same 4,500–64,500 ms measured window. All PCM and DMA records were retained by the independent scorer. The packaged app and its paired DNR3 blob are the only differing NOR regions; unchanged fixture digest is `eabaf47de20a7fb17728299af9e69e0de9b8762ff76485ff6a978fef912e7b8e`. Both captures have one valid DMA epoch, no flash writes, 5,170 active scored refills, and unchanged RAM usage (688 B above reserve).

| Metric | Baseline | Coordinate-only |
|---|---:|---:|
| Peak render | 12.817 ms | 12.764 ms |
| Active missed refills | 3,990 | 3,868 |
| Firmware XRUNs | 2,008 | 1,946 |
| Guard events | 1 | 1 |
| XIP headroom | 792 B | 808 B |
| Failed refills in each 15 s bin | 1041 / 1046 / 946 / 957 | 990 / 1002 / 939 / 937 |

The DMA arm tick was 2,784 modeled ticks (~0.967 µs) earlier in the candidate. Hence these are aggregate counts under the same test, **not** per-edge recovery or full PCM equivalence, and not a causal estimate of what every installation will gain. The timed PCM hashes differ. This is a modest observed improvement, not a pass; the peak remains 1.955 ms above the 10.809 ms bar. Still need both orders, wider scenarios and both boards.

- Baseline ELF: `2c05d9eeee8788c4635182b7fa840e52ba7a93e3a801a3913d1482e68a524482`; baseline raw DMA SHA-256 `45bea234decb1b8d71b7ca1c33f84f1ac99b9af267aca9fbba7c8ae9dca07b14`.
- Candidate ELF: `d59b28febd546c132d91c7004d380749b5f58658cf68a6fc8f88d4fe4e398eba`; staged FWSC `618b6a4de064cdf68dd392c02c841ed251a505ee01549dab13be0870e635cb22`; raw DMA SHA-256 `859c5a432a5268fd8230dde7be3da314bb3cc045825c8bcef7cf4e7627e95a95`.
- The full-domain fused versus staged coordinate oracle matches all 2^31 folded inputs. The original source recompiled to the archived drum909 object byte for byte with the same compiler flags. The only allocated changes for the coordinate experiment are d9_render, d9_render_sd, d9_tom_add_partial and d9_tom_seed_partial.

## Stick candidate: reconfiguration diagnosed

The exact candidate prefix captured a native Core 0 fetch fault and an explicit DMA **disarm** at 3,791.048 ms, after edge 265. The buffer address and geometry had not changed before disarm. The fault record shows vector 1, DBG 0x1000 (execute-window violation), PC `0x01c6fdc2` and RETS `0x01c0b0c6`. The latter maps back to linked `0x02003246`, immediately after the stick call at `0x02003242`. The copied sweep used a relative call to its new flash-only helper `0x02067f40`; when executed from SRAM that target incorrectly moves to `0x01c6fdc0` in the data pool, matching the fault PC to within the fetch halfword. This is not a slow refill, a sample-bank mismatch, or evidence that the audio math failed. Candidate-specific next correction is to address the flash helper absolutely and confirm it with native code inspection and the same prefix before any one-minute replay. This checkpoint does not contain a fixed or installable build.

Prefix raw DMA `2b0031c0acc1492f0e9c4161459e8aa0c10f32cc790f56c677cb0b1a3c2d6c98`; RAM `c4643c285938555f233ef586b109f12497d681c75a94b9db954a1ff5b7c8a569`. Same tape, no flash writes.
