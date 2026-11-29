# Next candidate: balance the reverse 808 prefix

This directory preserves an **uncompiled, unmeasured, opt-in source candidate** after the execution environment became unavailable. It is not a real-time result. The complete source checkpoint in the parent directory is still C23 at commit a3f7d3c0fd107a1edbd17a2a469f7a043e8c7a25. C24 and C25 were built and measured in the disconnected workspace; their complete source deltas have not been uploaded to this branch.

## Proposed change

`busy-tom-prefix.patch` adds `DNBOX_DIAG_BUSY_808_TOMS=1..3`. Leaving it undefined or zero keeps the old selection. Nonzero values require the existing `DNBOX_DIAG_PRENOTE_TOMS`, `X0X_S1C` and `X0X_ARP_ENGINE` features.

The new selection applies only when the existing planner assigns both kits to core 1, the subspan has at least 128 frames, and part A is a valid, owned Synth One with its arp enabled, held keys and no pending preset change. It extends the main core's existing BD/SD prefix by one, two or three contiguous tom lanes. The original silent-A heuristic remains first.

The prefix mask is still selected before peer launch. Main completes the prefix, synchronizes, publishes `eng_808_body`, and synchronizes again. Peer still waits for that publication, renders the complementary lanes, then performs the original shape/mix. No new persistent storage, job, barrier or bus-mixing operation is introduced. Independent source review supports this ownership argument; changed scheduling and takeover behavior still need execution tests. The active-A predicate and 128-frame threshold are placement heuristics. The safety properties are the reverse plan, contiguous partition, publication order and original accumulation order.

The patch was generated from the exact e2baf84 engine source plus the remotely saved C23 complete delta and applied successfully in memory. The runtime and 808 headers were checked for the named fields, constants and lane masks. This does not substitute for `git apply --check`, a C compile, a linked relocation audit or DSP parity on the restored C25/C26 source.

## Why this is the next experiment

The completed C25 passive replay matched the ordinary replay in all four capture hashes: PCM, DMA witness, RAM and NOR. At the worst callback, main spent about 1.004 ms waiting for the peer; peer spent about 4.028 ms in the 808 renderer and 3.943 ms in the 909 renderer. This makes workload distribution a concrete target.

The admission markers also showed that the proposed moving-edge BREAK shortcut would not have admitted the worst callback's spans. Keep that separate candidate out of the first balancing experiment.

| Last completed candidate | 8-second phase-zero peak | Failed physical refill edges | Audit state |
| --- | ---: | ---: | --- |
| C24 | 12.259 ms | 20 / 613 | Placement, callback provenance and native lease lifecycle passed |
| C25 | 12.019 ms | 9 / 613 | Hold: 48 generic callback sites unresolved |

The physical DMA half-period remains 11.605333 ms. Qualification still requires at most 10.809 ms and zero failed refills. Both measurements therefore fail the goal. The C23 24-second result, 13.258 ms with 443 / 1,992 failed refills, remains the latest completed sustained baseline.

## Resume without losing the newer work

First recover the disconnected workspace rather than replacing it with the older public C23 checkpoint.

- Implementation: `/home/agent/dnbox-realtime/canvas-native`, base e2baf84eb5eb51bf4f800fad38974c2785aa16e4, uncommitted C25 source.
- Complete saved deltas: `/workspace/scratch/9b06e26e3298/dnbox-resume-c24` and `/workspace/scratch/9b06e26e3298/dnbox-resume-c25`.
- C25 flags and build log: `/home/agent/dnbox-realtime/validation/combined-c25-flags.txt` and `combined-c25-build.log`.
- C25 ELF: `canvas-native/build/pool-exact909-elite/smk37-elite/x0x.elf`, SHA-256 `b01e82cfa900b0c8cb978d15f64920afaadb89e6da02a093754fc9c3323a27bb`.
- C24 frozen ELF SHA-256: `f0001998f194d194e5bae993db78c3c31146b0e425626f416b86a041a079ff49`.
- C25 trace reduction and capture identity: `validation/c25-passive/`.
- C24 self-contained audit and native lease proofs: `dnbox-resume-c24/overlay-audit/` and `dnbox-resume-c24/native-lease-proof/`.
- Current C25 audit hold receipt: `validation/delay-overlay-c23-audit/c25-audit3.json`.

Preserve all uncommitted changes and new files. C24/C25 snapshots have some losslessly compressed native files with restoration notes; their ELF files remain uncompressed. Inactive older build directories were archived only after exact member-hash verification. Do not discard those archives or claim their absent uncompressed paths mean missing source.

If this workspace cannot be restored, C23 is the latest complete public implementation. Reconstructing it is possible using the parent README and complete patch. It does not recover C24/C25 merely by applying this small proposed change.

## Other prepared C26 changes

These files existed in the workspace before the outage. They are **not contained in this directory** and must be recovered and checked before integration.

1. `validation/delay-overlay-c26-narrow/c26-narrow.patch`, `c26-fixed-owner.patch`, and `c26-resident-mp4.patch`: narrow the optional Chicago closure, add a guarded fixed-owner route and retain the generic packed reader in resident XIP. The fixed-owner model comparisons and isolated PI32 closure checks passed; final linked closure remains pending.
2. `drum-candidate/808-overlay-map/808-overlay-placement.patch`: move 14,232 bytes of 808 producer code into the quiet delay code lease while retaining shared math and required small helpers permanently. The staged host lane comparisons passed; final native dispatch, wake and relocation audits remain pending.
3. `drum-candidate/engine-resident/engine-orchestration-sram.patch`: reserve permanent SRAM for `engine_render`, `render_sub`, `run_job` and selected leaves. The flag-off native object was identical. The flag-on compile was interrupted. Fix the existing Chicago fault's absolute XIP `memset` anchor if `memset` is promoted into permanent SRAM; do not waive that audit.
4. `drum-candidate/pitch-octaves/pitch-octave-boot-pack.patch`: optional exact flash donor if needed. It costs 512 bytes of ordinary RAM; C25 has only 680 bytes free. Recheck the final map before enabling it.

C25 still retains the full 158,400-byte global delay ring. Its quiet boot lease is released before active delay writes, and there is no live reacquisition. Native C24 normal and wake tests each matched independent capture hashes; no-controller fallback stayed in XIP. Those results must be repeated on a candidate that changes the 808 dispatch. Do not infer equivalent timing for an active global-delay scene from the quiet-delay fixture.

## Required validation of the new prefix

Apply this patch to an isolated restored candidate and record its complete diff and flags. Integrate it before the permanent-engine placement change, then recheck every added predicate call against that placement; each must inline or use a proven resident target. Run values 0, 1, 2 and 3 as separate experiments, keeping the full fixture, strict 360 MHz emulator, 44.1 kHz stereo output, 512-frame DMA halves, guards and audio limits unchanged.

Before a full replay, compare the actual renderer's PCM, complete 808 owner state, send buffers and accumulation order across full and partial spans, active and quiet toms, solo/mute/send combinations and all admission declines. Exercise worker refusal, delayed publication, peer failure and takeover at prefix/remainder boundaries. Check that prefix lanes cannot be rerendered and that peer never reads an unpublished prefix. A mask-only model is insufficient. Include 127/128 and the observed 224/256-frame spans, and changes to Synth One's lazy peer-claim timing. Ordinary X0X_HOST builds do not execute the native forced reverse split. In particular, a peer halt after partial suffix state mutation needs an explicit recovery comparison; source inspection alone does not establish exact recovery at that boundary.

Compile the ordinary and enabled paths. Regenerate both target and live-ARP layouts. Run final linked relocation, typed callback provenance, relative dispatch-table and ordered-publication audits. Check application flash, ordinary RAM, permanent SRAM, the unchanged delay ring, pool reserve plus 512-byte margin, and fixed stacks/guards.

Then measure the complete eight-second phase-zero scene, not an isolated kernel. A killed run or missing footer is invalid. Keep normal-versus-observed capture identity when attributing a gain. A successful first phase must be followed by normal load-guard operation, sustained playback, other phases and roles, both Elite and Pro, and the relevant regression matrix.

No device writes, flashing, main-branch promotion, GitHub Actions, emulator timing changes or audio-limit changes are authorized by this checkpoint.
