# Native realtime continuation: C13

This is an unfinished, reproducible diagnostic source checkpoint from the user-selected c3f6a389 continuation. Apply the complete `candidate.patch` to e2baf84eb5eb51bf4f800fad38974c2785aa16e4. Real-time playback and installation qualification remain pending.

## Current implementation

The bounded 8,192-byte UI command tape preserves the SMC raster fallback and pixel output. Its complete canvas allocation is 15,872 bytes. Recovered SRAM holds closed 808 and Chicago renderers, Synth One setup and utility leaves, and exact sine and tanh tables reconstructed at initialization. Global delay storage, authored drum tails, six voices and the full scene remain intact.

Private passes reduce register pressure in the 808 hats, clap and cymbal and the 909 toms. The 909 sampler keeps seven individual ordered cursor stores. Its outlined snare retains the original state publication. BREAK and 909 share the existing exact precomputed IMA transitions; exhaustive predictor/index/nibble checks cover 93,323,264 combinations, and 4,705,792 BREAK frames match the preceding renderer. No extra IMA table is allocated.

Synth One retains native phase/exponent floor operations, fixed wet coefficients, control-refresh outlining and inline half-float widening. Stereo compressor update selection is shared across the three compressor points for each frame. Newly eligible held voices may enter the existing folded renderer after their original control tick. This last change is a sound approximation: all 695 factory/INIT records remained bit-exact under the existing compact test, while the edited six-note retrigger comparison measured at most 0.002914 dB level change and 0.517378 dB spectral RMS change, inside the unchanged 1/3 dB limits. Candidate serial, worker and 5,070 forced recovery cases agree.

Chicago's additional sparse route keeps the original index-2 dual-saw waveform, accumulation order, ramps and hard-sync pairs. The Drive integer shift/feedback simplification preserves wrapped arithmetic and the original signed output clamp. Compact software FMA alignment and full-reference rounding retain exact results in 3,008,000 host oracle cases. The 808 clip and expm1 polynomial changes retain their original finite-admitted Horner order and two-rounding arithmetic.

TIMER5 retains the original input scan and guard checks, with bounded slot arithmetic, explicit eight-word checks and an outlined deferred polling body. Prepared-block rendering, Room committed-read, static serial voice planning, the snare compiler fence, early all-dry scheduling and master multipass remain disabled.

## Verified limits and playback

| Resource | C13 Elite usage | Capacity |
| --- | ---: | ---: |
| Application flash | 550,584 B | 552,672 B |
| Ordinary RAM | 101,796 B | 102,400 B |
| Protected DSP code | 39,176 B | 39,680 B |
| Pool | 291,384 B | 300,224 B |

The pool retains its 8,192-byte reserve plus 648 bytes. The replay left 1,872 of the second core's 4,352 user-stack bytes untouched. Both instruction decoders agreed on 1,201 protected control transfers. The 808 hat, 909 tom and 808 clap retained their original 23, 19 and 15 ordered owner writes. The signed relative 808 dispatch tables remain bounded and internal.

The eight-second strict 360 MHz phase-zero scene still **fails**: **13,168 microseconds maximum callback and 107 of 613 failed physical refill edges**. The physical period is 66,846,720 emulator ticks, or 11.605333 ms; the engineering target remains at most 10,809 microseconds and zero failed refills. Six live arp keys, Delay and Room, eleven triggered rows of both kits, Chicago, BREAK and complete authored tails were verified. The exact Elite ELF SHA-256 is `b3cda3b33b9cb89378c62389e425d02f8ef8b86ae1b18039da0b07a82be4354e`.

Passive probes reproduced the unobserved PCM, DMA, complete RAM and NOR byte for byte. The worst IRQ began at 7,178.642954 ms and returned at 7,191.812809 ms. It included 484 attempted frames on the additional Chicago sparse path.

| Candidate | Peak callback | Failed physical refill edges |
| --- | ---: | ---: |
| C10b | 13,656 us | 164/612 |
| C11 | 13,592 us | 122/613 |
| C12 | 13,466 us | 109/613 |
| C13 | 13,168 us | 107/613 |

Peak locations and scheduling change between candidates. These complete-scene measurements do not attribute a precise gain to each individual edit.

## Reproduce

Create a clean worktree at e2baf84 and apply `candidate.patch`; do not layer this complete delta over an older diagnostic patch. Use the toolchain, SDK, controller templates and fixture setup in the parent handoff. Run `build-diagnostic.py` from the patched worktree with model `elite` or `pro`, `continuation/five-settings.json`, and this directory's `flags.txt`. The settings retain the pinned diagnostic identity and native profile name.

After linking, run `audit-prepared.py ELF`, `audit-808-tables.py ELF OBJDUMP`, and `audit-drum-publication.py ELF OBJDUMP`. Stage with `fixture/stage.py`, then run `fixture/replay-live-arp.py --offsets 0 --dma-witness --diagnostic-full-tail` using the matching target layout. A timing failure exits 1. The independent physical-clock reducer verifies cadence and complete shot coverage.

## Remaining work

Reduce the full workload further. Experiments in progress cover exact dispatch/control work, safe buffer reuse, SRAM placement and scheduling. A qualifying build still needs Pro, sustained playback, other phases and roles, the normal load guard and the remaining regression matrix. Physical endpoints were offline at handoff; no device writes were performed. This checkpoint is not an installable release or a real-time success claim.
