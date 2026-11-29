# Stock-clock heavy load: exact optimization trials, not a release

Target: zero stale spans or late events, both models, 360 MHz, worst block no more than 10,809 µs. Keep all Synth One controls, ARP, Delay, Room8, installed drums, inputs, and project behavior. SuperJ stays parked. No hardware writes or installer changes.

## Release-shaped source comparison

Includes the physical input fixes and engine-owned automation/project format on top of the diagnostics, not just the isolated timing benchmark. The recovery patches in release-shaped/ are numbered chunks of **one** source diff against e00f689dcab38f396dc23325e0f8eef515925489; concatenate in lexical order and use git apply --check before applying. This snapshot is **not** the final shipping source. Its Pro and Elite app XIP is 3,364 and 3,356 B free. Both have 27,464 B over the unchanged 8,192 B pool reserve and 232 B FDATA free.

| Stock 360 MHz | Worst block | Completed halves | Nonzero stale spans | Late events |
|---|---:|---:|---:|---:|
| Release-shaped Pro, six solo | 10,681 µs | 391/391 | 0 | 0 |
| Release-shaped Elite, six solo | 10,712 µs | 391/391 | 0 | 0 |
| Release-shaped Pro, six + both kits | 16,250 µs | 340/391 | 49 | 50 |
| Release-shaped Elite, six + both kits | 16,224 µs | 340/391 | 49 | 50 |

Both models used real USB notes after the stock panel sequence launched both kits. The separate stock fixture uses its own preset effect settings; it is not evidence for Delay and Room8 forced wet. An exact combined release needs a separate wet fixture as well as the stock and solo checks.

REC 37 keys (1,250 cases), held key input path (18,001 cases), v16 browser payload/CRC, and engine-owned automation checks passed. One legacy runtime test expects resetting while a physical note is held to succeed immediately, which contradicts the requested held-note behavior; retain the new deferred/busy behavior.

## Independent timing comparator

Full-cycle table Pro baseline 15,430 µs, 49 stale spans, 50 late events and 341 completed halves. The corrected 808 prefix scheduling moves kick/snare to core 0 while core 1 starts the 909. Bit-identical lane recurrence in host (30,000 blocks, 3,824,078 frames, all four buses and 3,628 B final kit state). Native Pro 15,441 µs, 42 stale spans, 43 late events, 347 completed halves and one in flight. All seven saved stale spans occurred before the six notes arrive. Of the post-note stale spans, both runs have 37. With no synth note injection, the same change moves 12,963 to 11,893 µs and 24 to 6 stale spans. This is a scheduling lead, not a heavy-load pass.

The 909-only sampler-local change records 15,418 µs in the heavy mix (49 stale) and cuts the 909-only stale spans from 22 to 16. Other 909/808/voice/effect optimization patches here are isolated experiments; exact host output is not a deadline pass.

The final PCM/scope pairing preserves output, ring content, cursor and odd-length handling in 20,000 host blocks at -O0, -O2 and ASan/UBSan. Native Pro is worse at 15,933 µs and 49 stale spans; no net RAM saving and costs 256 B of XIP. Reject. Master O3 and O3+restrict generated the exact same stock firmware package, so they cannot reclaim render time. Application still packs cold display and table savings from earlier diagnostics.

Measured at stock clock with the existing exact pinned emulator. No changing the model, clocks, project, audibility, existing reserves, or workload to claim a pass.

The composed 808 prefix + 909 sampler trial reached 40 stale spans, 41 late, 349 completed, at 15,515 µs worst. Those nine saved spans also all preceded Synth One note-on (3 before, 37 after). With no injected notes it reached 11,813 µs / 4 stale / 387 complete. This localizes the remaining heavy-load timing problem rather than closing it.

The corrected 808 prefix transferred to release-shaped Pro: 16,250→15,636 µs, 49→43 stale, 50→44 late, 340→346 completed; 3,124 B XIP free with unchanged pool margin. The linked candidate remains only a diagnostic. Separately, master LTO reduced XIP 72 B but regressed strict Pro timing to 15,971 µs with 49 stale, so it is not selected. The twin oscillator reuse saved 651 µs in solo without changing the complete PCM, but did not reduce stale spans when tested alone with both kits.
