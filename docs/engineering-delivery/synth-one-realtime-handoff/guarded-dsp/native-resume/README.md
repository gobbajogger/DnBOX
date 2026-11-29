# Native realtime continuation

This is a reproducible, unfinished diagnostic source checkpoint from the user's c3f6a389 continuation. It applies to e2baf84eb5eb51bf4f800fad38974c2785aa16e4. It is not a realtime or installation qualification.

The candidate compresses the UI canvas into a replayable command buffer, uses the recovered SRAM for closed native 808 and Chicago renderers, expands the exact sine table during initialization, and includes exact sampler, stereo compressor and master changes. The UI implementation includes the SMC raster fallback correction. Prepared block rendering is present as a disabled experiment. The candidate retains the original sound engines, global delay storage and authored drum tails.

The diagnostic Elite build uses 550,860 application bytes, leaving 1,812 bytes of flash, 97,672 of 98,304 ordinary RAM bytes, and 293,304 of 302,144 pool bytes. The pool retains its 8,192-byte reserve plus 648 bytes. Guarded code uses 35,184 of 41,856 reserved bytes. The original stack bounds are retained.

The complete strict 360 MHz phase-zero live shot at this source still FAILS: peak 14,179 us, 221 of 612 physical refill edges failed. The independent DMA period is 66,846,720 emulator ticks (11.605333 ms). The required engineering target remains at most 10,809 us and zero failed refills. Six live held arp notes, wet Delay and Room, all 11 triggered rows of each kit, Chicago, BREAK and complete drum tails were observed. Pro, longer playback, other phases, normal load guard and physical playback remain pending. The earlier B3 experiment reached 13,954 us and also failed; this checkpoint adds corrected UI behavior and more code space, not a proven speed improvement over B3.

## Reproduce

Use the toolchain, SDK, controller templates and fixture setup in the parent handoff. `candidate.patch` is a complete delta from e2baf84; do not layer it over an older diagnostic patch. Create a clean worktree at that commit and apply it. Run `build-diagnostic.py` from that worktree with model `elite` or `pro`, the existing `continuation/five-settings.json`, and this directory's `flags.txt`. The settings retain the pinned 0.0.0 diagnostic identity and native profile name.

After linking, run the existing `audit-prepared.py` on the ELF and this directory's `audit-808-tables.py ELF OBJDUMP`. The latter checks the four relative dispatch tables in the full 808 renderer; the direct-transfer audit alone does not cover them. Stage with `fixture/stage.py` and replay with `fixture/replay-live-arp.py --offsets 0 --dma-witness --diagnostic-full-tail`. Use the exact layout probes and full duration; a failed timing score exits 1 and is expected for this checkpoint. Run `fixture/replay_clock.py` to check complete physical cadence and shot coverage.

The 909 sampler keeps per-sample envelope writes and seven separate span-end cursor stores. The two native SAT16 instructions were checked independently over every possible predictor-plus-delta sum in raw and fast emulator execution. The linked compressed tanh table reconstructs all 1,026 original binary32 entries exactly. Both instruction decoders agree on 1,030 direct transfers; all four relative 808 tables are bounded and internal. These checks support further experiments; they do not convert the failing playback result into a pass.

## Active next experiment

A separately reviewed prototype renders Synth One dry voices earlier on core 1 into its existing output buffer, while core 0 renders an adjustable 808 prefix and BREAK before consuming the original wet path. Private producer state and published voice state fit the existing two workspaces. Its 157 host DSP, arp and mailbox checks pass; its first native link exceeded flash by 360 bytes. A separately checked size pass now links with 164 bytes free, below the required 1,024-byte budget. Native size, admission coverage, full critical-path timing, stack use and recovery are still being measured. Keep the legacy split available until an actual timing and state comparison supports replacing it.
