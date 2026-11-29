# Native realtime continuation: C10b

This is an unfinished, reproducible diagnostic source checkpoint from the user-selected c3f6a389 continuation. Apply the complete `candidate.patch` to e2baf84eb5eb51bf4f800fad38974c2785aa16e4. Real-time playback and installation qualification remain pending.

## Current implementation

The bounded 8,192-byte UI command tape preserves the SMC raster fallback and complete pixel output. Its complete canvas allocation is 15,872 bytes. Recovered SRAM holds closed 808 and Chicago renderers, Synth One setup and utility leaves, and exact sine and tanh tables reconstructed at initialization. Global delay storage, authored drum tails, six voices and the full scene remain intact.

Separate private passes reduce register pressure in the 808 hats and clap and the 909 toms. The 909 sampler preserves seven individual ordered cursor stores. Synth One retains exact native phase/exponent floor operations, fixed wet coefficients, control-refresh outlining and inline half-float widening. Chicago's additional sparse route preserves the original index-2 dual-saw waveform, accumulation order, ramps and both hard-sync pairs. TIMER5 retains the original scan and guard checks, with bounded slot arithmetic and explicit eight-word guard checks.

Prepared-block rendering, Room committed-read, the snare compiler fence, early-dry scheduling and master multipass are disabled in the current flags. Their source remains available for comparison. The current SRAM boundary includes 256 bytes reclaimed from unused ordinary RAM; pool and stack boundaries stay fixed.

## Verified limits and playback

| Resource | C10b Elite usage | Capacity |
| --- | ---: | ---: |
| Application flash | 550,872 B | 552,672 B |
| Ordinary RAM | 101,788 B | 102,400 B |
| Protected DSP code | 38,952 B | 39,680 B |
| Pool | 291,384 B | 300,224 B |

The pool retains its 8,192-byte reserve plus 648 bytes. The replay left 1,872 of the second core's 4,352 user-stack bytes untouched. Both instruction decoders agreed on 1,185 protected control transfers. The 808 hat, 909 tom and 808 clap retained their original 23, 19 and 15 ordered owner writes. All four relative 808 dispatch tables remain bounded and internal.

The eight-second strict 360 MHz live phase-zero shot still **fails**: 13,656 microseconds maximum callback and 164 of 612 failed physical refill edges. The physical period is 66,846,720 emulator ticks, or 11.605333 ms; the engineering target remains at most 10,809 microseconds and zero failed refills. All six live arp keys, Delay and Room, eleven triggered rows of both kits, Chicago, BREAK and complete authored tails were verified. The exact Elite ELF SHA-256 is `45f380651d816ebef7177c06124183b7192efb79cb49cd8b6f13fce81e46fb6d`.

Passive probes reproduced the unobserved PCM, DMA, complete RAM and NOR byte for byte. The worst IRQ began at 6,368.561929 ms and lasted 13.659429 ms including entry and return. It included 492 attempted frames on the new Chicago sparse path, and the completed replay had zero Chicago rollbacks. Its 909 render included six triple-tom calls, unlike the earlier C7 peak. The current work therefore follows the new profile rather than extrapolating the old peak.

C8 measured 13,874 microseconds and 192 failed edges. C9, with master multipass, measured 14,153 microseconds and 175 failures. C10 exceeded protected code capacity and was not played. C10b removes master multipass and includes the explicit TIMER5 check implementation. Changes in maximum callback location mean these combined results do not attribute a precise gain to each individual edit.

## Reproduce

Create a clean worktree at e2baf84 and apply `candidate.patch`; do not layer this complete delta over an older diagnostic patch. Use the toolchain, SDK, controller templates and fixture setup in the parent handoff. Run `build-diagnostic.py` from the patched worktree with model `elite` or `pro`, `continuation/five-settings.json`, and this directory's `flags.txt`. The settings retain the pinned 0.0.0 diagnostic identity and native profile name.

After linking, run `audit-prepared.py ELF`, `audit-808-tables.py ELF OBJDUMP`, and `audit-drum-publication.py ELF OBJDUMP`. Stage with `fixture/stage.py`, then run `fixture/replay-live-arp.py --offsets 0 --dma-witness --diagnostic-full-tail` using the matching target layout. A timing failure exits 1. `fixture/replay_clock.py` independently verifies physical cadence and complete shot coverage.

## Remaining work

Reduce the full workload further. Current candidates cover serial voice dispatch, compressor update dispatch, additional sound-preserving RAM donors and the newly measured 909 hot paths. A qualifying build still needs Pro, longer playback, other phases and roles, the normal load guard and the remaining regression matrix. Physical endpoints were offline at handoff; no device writes were performed. This checkpoint is not an installable release or a real-time success claim.
