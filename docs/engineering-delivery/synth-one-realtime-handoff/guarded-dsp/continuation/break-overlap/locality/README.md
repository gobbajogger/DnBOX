# Full-arrangement follow-up: code locality and worker lead

This is reproducible diagnostic evidence on `d0e2d3b`, continuing the early BREAK patch.
No release build, fixture cuts, device writes, candidate promotion, faster clock, or
virtual cache was used. The workload verifier saw preset 518, live six-note ARP,
Room and delay, Chicago, BREAK, all 11 rows of each kit, original tails, and no NOR
changes. Fallback emulator `fdd1504d`, 360 MHz, 512 frames, 44.1 kHz. The table counts
firmware XRUNs, **not** the newer emulator's independent byte-coverage witness.

| Model and run | Variant | Peak µs | XRUNs |
|---|---|---:|---:|
| Pro 8 s | Early BREAK control | 14540 | 110 |
| Pro 8 s | Eight publication tiles | 14571 | 107 |
| Pro 8 s, +2 ms | Eight publication tiles | 14829 | 104 |
| Pro 8 s | Room HP and crusher leaves in guarded SRAM | 14549 | 108 |
| Pro 8 s | S1 -O3 without unrolling | 14652 | 111 |
| Pro 8 s | Three hot Chicago units at -Os | 14592 | 108 |
| Pro 8 s | Share LCD transfer and LED waveform storage | 14602 | 108 |
| Pro 8 s / +2 ms | Ring + Room + Chicago combination | 14902 / 14903 | 104 / 104 |
| Elite 8 s | Same combination | 15257 | 106 |
| Pro 24 s | Earlier BREAK-only checkpoint | 15434 | 799 |
| Pro 24 s | Ring + Room + Chicago combination | 15018 | 767 |

The combined version gained 416 µs and 32 underruns over the earlier long run,
but worsened peak time on both short runs. Do not promote it. The stock target
remains 10,809 µs, 0 missed refills, and eventual verification with ordinary
load protection and independent byte coverage. Native effects audio
equivalence is not established by workload admission or PCM hashes of misaligned
runs.

The display/LED donor recovers 1,112 B in the linked pool, without changing the
reserve. Its independent clip-grid pixel bench is **not** proof of this whole
hardware transfer patch. The memory-sized Chicago build leaves 1,360 additional
app flash bytes but is 52 µs slower at peak. Room + crusher add 88 B to the
existing executable island (19,536 B total) and were present in the verified
SRAM copy. The deeper ring uses 960 more bytes inside the already allocated
workspace; unchanged link budget. `test.py` exhausts abstract schedules and prefix
recovery, not DSP or MCU deadlines.

909 tom shape+DC fusion and batched envelope publication were exact in host
differentials. The matched d0 Pro without early BREAK is 15,086 µs / 111 XRUN.
Fusion worsens it to 15,300 / 113; publication batching to 15,746 / 114. Neither
is accepted.

## Reproduce

Apply the parent's `break-overlap.patch` to a clean d0 tree. Use its build,
stage and fixture runner with the old-emulator mode (without `--dma-witness`).
For each variant choose a fresh `d0-<variant>` build profile and adjust the
stage script's build path and output prefixes accordingly.
- Ring: add `deep-ring.patch` and use `ring-flags.txt`.
- Room: add `room-hot.patch` and use `room-flags.txt`.
- Compiler: use the corresponding settings JSON with the parent's flags.
- Combination: apply both ring and Room patches, use `combo-flags.txt` plus
  `chi-settings.json`. Display donation is excluded.
- Display: apply `guarded-dsp/latest/canvas/dma-sharing.patch` plus the same
  `room-hot.patch` linker layout, with no Room routing flag (direct calls stay
  in flash). The ring patch was present but its only added option stayed off.
  settings or flags.
- 909: apply either 909 patch to d0 without the early BREAK patch. See its
  paired host and native receipts. Do not stack these variants.

For the separate 12–13 s steady-state flash profile, run the Pro early BREAK
package and matching fixture for 14 s with
`FM1_TPROF=profile.txt,12000,13000` and the exact archived inputs. Pass the ELF,
RAM dump and raw profile to `profile-summary.py`. Counts include foreground
display work and interrupts as well as audio; instrumentation is directional,
not a substitute for independent DMA scoring. The main-core miss list is led
by `s1_part_render` (8,005 of 78,492); the peer is led by
`original_chicago_backend_render` (2,726 of 27,506), not 909 cymbal input.
Use this to prioritize a larger reduction of resident code working set, rather
than repeating isolated leaf placement or 909 instruction-count tuning.

## Old observer is not a replacement release gate

The restored runner has an older `FM1_DNBOX_MAP` / `FM1_DNBOX_TRACE` observer,
but rejects the no-loop-skip timing flag. A special Pro build using
`X0X_ENGINE_PROFILE=1` and exporting the compiled fixed-plan selector produced
614 DMA edges and 613 completed calls plus one in-flight at shot end. It
printed a 9,469 µs peak, **but skipped 19,103,491,034 model ticks** and visibly
changed the input delivery. Discard this timing. The ordinary no-skip
full-arrangement numbers above remain the only valid comparisons for this
runner. The old observer also lacks the pinned witness's independent byte
coverage and active-bank fingerprints.

The aggregate flash miss counts cannot distinguish capacity pressure from
repeat set conflicts. A pinned ordered access trace would be useful: reproduce
the actual cache misses first, then compare a fully associative equal-capacity
model and stage a placement trial only if a few measured conflict groups
dominate the late window. Neither the ideal-XIP sensitivity nor an
instrumented short replay is permission to waive the full-arrangement gate.
