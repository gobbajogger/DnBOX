# Frame-local Synth One control reuse: exact but slower at full load

Test-only; preserve the shipped reference kernel and the exact 156-row release bar. This is an opt-in experiment on the same native inline-pair base and exact Pro #867 + #900 full arrangement: 8.5 seconds, phase 0, six held roots per lane, authored FX, both drum kits and BREAK tape. No hardware was written or measured. No guard or timing limit was moved.

## Why test this

The passive exact-image replay around refill edge 378 sampled 3,072 generic voice calls and 384 instances of each of six control route calls on **each** core. The full DAC, raw DMA, RAM and NOR match the non-instrumented replay byte-for-byte. The patch and count script decode actual SRAM PCs using the image's published hot-island relocation, not XIP addresses that never executed. Run the pinned strict runner with `FM1_DNBOX_FRAME_CONTROL_WINDOW=14651018514:14688375000` and `REPLAY_VARIANT=framecontrol-linked`, then use `python3 count.py <case-dir>`.

Compute six shared values lazily within one serial sample: pitch scale with modulation, FM index, balance, resonance, cutoff and envelope amount. Retain per-voice phase, pitch, filtering, envelopes, ordered sum and RNG; no context survives to the next sample. Prepared admission and split/partial lower fallback keep their own paths with no shared frame context. Host hashes match reference PCM plus normalized live voice states/RNG/LFO for 906 presets and 13 directed live-edit presets. The host bench stub does not launch a real peer and does not prove the concurrent split path.

## Native build

Apply `merged-frame-control.patch` (or inspect the two rejected predecessors) to the reconstructed inline-pair source. Use `frame.flags`; the fixed-routing diagnostic uses the already published equal-estimator force-plan patch and `frame-force6.flags`. Build ordinary direct Pro with exact SDK/toolchain; no ROM guard changes. `native-r3-disassembly.patch` selects the correct Pi32 r3 instruction decoder for the full app listing. Prior default objdump split a 4-byte FPU add and adjacent 2-byte register move into an apparent branch. The vendor tool in r3 mode, an independent decoder, existing guard tests, and complete relative-transfer and layout audit agree. The app ELF, app bytes and package were separately reproduced byte-for-byte without changing ROM safety checks.

The first cache prototype exhausted flash by 360 B and the second by 72 B, also colliding with RAMHOT/delay-ring bounds. Consolidated generic dispatch fit: 436 B XIP free, 688 B above the pool reserve, no audio queue, full delay allocation. Test input object and region seeding are identical to the linked mixed two-engine frame-0 fixture.

| Routing | Baseline peak | Cache peak | Baseline → cache firmware XRUN | Baseline → cache bad independent edges | Guard |
|---|---:|---:|---:|---:|---:|
| Adaptive | 12.978 ms | 13.250 ms | 174 → 174 | 347 → 347 of 669 | 1 → 1 |
| C1 forced 808 + A | 12.966 ms | 13.009 ms | 175 → 175 | 349 → 349 of 669 | 1 → 1 |

Fixed-routing DAC is byte-identical across the complete stressed replay. Adaptive DAC cannot be declared identical after a different refill schedule. The fixed-route test shows the slowdown is not entirely planner choice. Reject the cache as a playback improvement; do not advance it to Elite or Nightly. Next experiment groups serial voices in one generic call per sample instead of adding passed context and stack pressure to each call. Keep original sample order and one native kernel, and re-verify before making timing claims.
