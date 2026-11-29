# Full-quality #518 Pro: voice, kit and Chicago throughput

These are **diagnostics**, not installer inputs. Matched no-shedding runs: guarded stock 360 MHz hardware model, pinned emulator/controller and exact input project, six held Synth One voices with wet Delay and Room8, both programmed kits, Chicago and original 909FL BREAK. The no-shedding comparison uses the existing `X0X_DIAG_DISABLE_LOAD_GUARD=1` diagnostic flag in **each** image. No clock change, voice limit, effect cut, project substitution, added output latency or flash writes.

| Full mix, Pro | Peak µs | Late reports | Completed halves | Repeated spans / frames | XIP free | Pool over reserve |
|---|---:|---:|---:|---:|---:|---:|
| Matched no-shedding control | 20,784 | 172 | 443 | 171 / 87,552 | 1,552 B | 27,124 B |
| Typed 808 body engines | 20,902 | 171 | 444 | 170 / 87,040 | 1,568 B | 27,124 B |
| 909 bounded cymbal prefix cache | 20,818 | 171 | 443 | 171 / 87,552 | 1,096 B | 8,692 B |
| 909 direct cached spans | 20,911 | 171 | 444 | 170 / 87,040 | 344 B | 8,692 B |
| Chicago immutable filter lookup metadata | 20,954 | 171 | 443 | 171 / 87,552 | 1,136 B | 19,900 B |
| Synth One settled bitcrush and phaser path | 20,922 | 172 | 443 | 171 / 87,552 | 1,456 B | 27,124 B |
| Move one Synth One voice to the main core (3+3) | 21,191 | 172 | 443 | 171 / 87,552 | 1,552 B | 27,124 B |

See [pinned input and render receipts](results.json). The 808 variant completed one more half and repeated 512 fewer frames, but peaks later and still has 170 repeats. The fastest 909 cache saves about 17–25% in the isolated host test, not on the loaded target, and consumes too much XIP for release. Both 909 caches were present and initialized in native RAM; no claim about exact runtime admission ratio. None closes the gap to 10,809 µs or continuous output. Do not stack best numbers across arms.

- Typed 808 patch: 61,440 actual host blocks per compiler setting, 7,853,399 frames, exact existing state and four buses; O0 and O2. The blanket voice dispatch became typed loops, not shortened tails.
- 909 patches: 23,280 actual matched engine blocks each at O0/O2, exact four buses and 7,648 B engine state. Sample/index data occupies 18,432 B of pool. New boot-only decode, bounded fast span and the existing path past the prefix. Exact source and host case in `909/`.
- Chicago metadata patch: prepared at boot and read-only thereafter. Keeps original quantization and residual arithmetic; fallback before initialization uses the existing decode. Exact full A/E table before and after boot and random-access digest across 4,000,000 pairs at O0 and O2. Metadata uses 7,224 B of pool. Host lookup alone is about 42% faster at O2; the workload did not speed up.
- Synth One guard patch: avoid repeated bitcrush logarithm only at an actual binary32 fixed point, preserve active LFO, skip only a fixed-zero phaser (no state update in original zero path). Live edits, exact PCM and full state over 7,127,920 stereo frames, all 694 factories plus INIT; separate controlled INIT worker arm exercised all seven injected faults on the host. The LP multiply reuse is only compiled with S1C_DLAA; the tested native profile uses S1C_DLAA=0, so that helper cannot account for the native performance. It passed a separate compiled leaf test (28,805,590 matching frames per optimization level). Loaded PCM hash changes across variants because callbacks already miss deadlines; host equality is not a claim that these overloaded native captures are identical.
- [Private kit-plane scheduling](kit-handoff/README.md): separate matched pair **with default adaptive behavior enabled**, not a row in the above table. Moving kit finalization to the main core loses four completions, adds 2,048 repeated frames and raises peak from 20,795 to 20,976 µs. Flash margin falls to 868 B and fault journals consume 11,240 B. Seal/fault model only, not native fault proof.

## Guard quality witness

10,809 µs peak is not by itself a proof of original tails: from cold, callbacks steady at 9,984 µs activate the default guard on the 70th callback. One activation can alter audio for much of a replay. `guard-observer.py` checks the actual linked symbol widths, one-boot sanity, same-run counter delta, both boundary states, and the exact normal 808 quiet value. A missing guard is red, including deliberate no-shedding diagnostics. For a constant-folded enable flag, use the CLI option **only** with independently verified default build flags and linked behavior, with no runtime disable path. Proof of exact input identity, uninterrupted boot, independent every-bank refill coverage, original sound, and deadline remains separate. The old stock trace does not prove whole-bank writes. A no-shedding diagnostic result is never a normal default build pass.

## Reproduction

Use the same guarded source composition as [the preceding diagnostic](../actual-fx-cost/README.md); the underlying source is e00f689d. Keep the matrix diagnostics under `/tmp/dn-real/d` and source under `/tmp/dn-real/src` for the saved local drivers, or adjust the driver paths. Copy into independent variants and apply one patch to each. Set `EXTRA=-DX0X_DIAG_DISABLE_LOAD_GUARD=1` (also `-DDNBOX_CHICAGO_BOOT_META=1` for the Chicago arm; `-DDNBOX_S1_FIXED_CRUSH=1 -DDNBOX_S1_LP_EXACT=1` for the Synth One arm; the 808 and 909 source patches need no additional switch). Use the stock compiler, `buildPro.sh SOURCE OUTPUT`, identical FDATA/project data and verified companion controller. Use `no-shed-table.py` on the completed captured matrix. Use buildThree.sh to test 3+3 with no other code change. Source, checks and hashed input receipts only; no installable firmware or raw instrument assets published.
