# Parallel V3 engine trials at 396 MHz

This records opt-in diagnostics on [pinned V3](UNIFIED-V3-RECONSTRUCT.patch.txt).
No defaults, scheduler routes, mix order, audio buffer sizes, or hardware
configuration are changed. Current results are emulator only.

## P0: generic Synth One and 808

[Grouped noise LFO lookup](V3-S1-GROUP-NOISE.patch.txt), enabled with
`-DDNBOX_DIAG_S1_GROUP_NOISE_LFO=1`, resolves the noise modulation once
per audio frame for the grouped generic voices, without reordering RNG or
PCM arithmetic. Host tests matched PCM and state on 1,920 focused frames,
all 906 presets and 16 live edits. In exact native Pro #303/#649 frame
186368, Core 1 performed 3,072→512 noise-route calls: the generic body
saved 44.24 µs (1.41%); waveform-helper cost did not change. Core 0 did not
exercise this noise route and its generic body cost increased ~5 µs.
Those figures cannot be added to compute callback time.

[808 compact meter](V3-808-COMPACT-METER.patch.txt), enabled with
`-DDNBOX_DIAG_D8_COMPACT_METER=1`, removes a redundant raw-lane meter
pass when the stereo mix has settled and uses the bypass path. Host
coverage: 8,010 exact blocks, 1,467,652 frames, four output buses and
complete kit state; 122,664 actual admissions.

Matched Pro 396 MHz short heavy replays, 671 independent refills per arm:

| Pair | Candidate | V3 → candidate missed refills | V3 → candidate peak |
|---|---|---:|---:|
| #303/#649 | S1 only | 65 → 30 | 12.244 → 12.116 ms |
| #715/#859 | S1 only | 137 → 34 | 12.254 → 11.992 ms |
| #863/#637 | 808 only | 2 → 2 | 11.694 → 11.641 ms |
| #863/#637 | S1 + 808 | 2 → 0 | 11.694 → 11.408 ms |

Guard was active in every arm. On #863/#637, 808-only was bit-identical
across the capture; the combined diagnostic first differs after 749,568
identical bytes around the restored DMA refills, so it is not a full native
PCM-equivalence proof. The first heavily loaded frame (186368, physical flip
365) had 2,048 bytes ready on V3 and 808-only, and 4,096 on the combined
image. No release pass or 30% generic DSP claim. Combined reverse and
Elite timing, long replay, and full target suite remain open.

| Pro candidate | ELF SHA-256 | Raw FWSC SHA-256 |
|---|---|---|
| S1 only | `ae3853c82cb59734912d2e15257bb81857057817e09736ac79bed7d7f5623498` | `64dfd46d2603cc5f51679902119f9e99a814a5208d516a09acb9e485593b587a` |
| 808 only | `4c89a22858a83755a9d573109323f02336e8773f5caf9f40dfcf2ff63913044c` | `a8a90e0c60bb2ed42141cb4af3e25d0285ffa4e6181e0bc9bbf790241b72d5c5` |
| S1 + 808 | `22bca32fc55203ac4aa84694afa5d827eb88570d1953ea349d1784988259b81c` | `467247e0b90a0d8c27b3a0c7f6e665999a1f85843f5a18c3fd29611e9250e0ca` |

## Separate host-verified engine candidates

| Engine | Candidate and switch | Status |
|---|---|---|
| Chicago | [MP4 finite checks](V3-CHICAGO-MP4-FINITE.patch.txt), `DNBOX_DIAG_CHICAGO_MP4_FINAL_FINITE` | 81 programs and 12 FX scenes, 1,956,765 exact frames and state. Native nonfinite behavior and timing not qualified. |
| Miami | [Silent odd phase-only](V3-MIAMI-ZERO-ODD.patch.txt), `DNBOX_DIAG_MIAMI_ZERO_ODD` | All 30 programs matched captured PCM and workspace/state, including long idle and retrigger. No native timing. |
| 909 | [Tom tile local DC history](V3-909-TILE-LOCAL-DC.patch.txt), `DNBOX_DIAG_D9_TILE_LOCAL_DC` | Exact four buses and state over 24,560 blocks each at O0/O2, 109,542 admitted tiles. No full link or native timing. |

## Separate scheduling work

Moving the 808 to Core 0 is not just changing a mask: current split mode
can still run its prefix on Core 1 before that core starts the bass job.
The proposed route must explicitly establish prefix and scratch ownership,
retain ordered 909 → 808 → Bass A → Bass B → BREAK accumulation, and
validate the whole refill. None of the DSP results above implements that
route. Keep the existing scheduler on uncertain predictions.
