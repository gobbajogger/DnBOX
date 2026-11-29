# Exact Synth One worker admission for stationary LCUT/LFENV modulation

Apply `lfo-worker.patch` to the full-sine/lazy-peer render composition. This is an experimental worker route, not a new FX law or preset change. The only broadened admission is LCUT/LFENV: all original MONO/NOISEV/other-voice-LFO/ungated/stage/fixed-parameter checks remain. When one of these routes is active, the four rate/amount controls must also be exact binary32 fixed points if smoothed, and shapes are unchanged raw controls. Worker applies the stock LFO tick once before each frame's upper voices on its private synth snapshot. Modulated work remains frame-major if the no-route worker is built voice-major.

The main LFO live state continues its original progression for lower voices, tremolo, bitcrush, and effects. A 32-byte launch seed sits in the caller's render stack and is never written by the worker. For partial completion or timeouts, replay the already-consumed upper-voice frames against that seed, with exactly one LFO tick before each frame. Main's current LFO (including phases, smoothing, and both outputs) is restored before rendering the current sample. A terminal mailbox failure uses the same recovery through the final consumed sample. No shared workspace or pooled storage increases; the helper uses 32 additional bytes for a temporary saved live LFO only on recovery.

## Verification

- All 694 packed factory presets plus INIT: 8,573,419 exact stereo frames and complete engine/arena state; existing general harness exercised 54 submissions and 10 partial faults.
- Focused `check-lfo.sh` exercises six held voices on factory **After the storm** (607, pack index 606) and six INIT-derived synthetic two-LFO variants. Across 99,082 frames, all outputs and full state exactly match serial DSP, including each case's 12 partial faults, 12 timeouts, 12 terminal ACK failures and 12 launch refusals. Run with `WORK_SPLIT_START=1 WORK_TILE=112` and pass reference and candidate source roots. Candidate compile may use an isolated directory containing the four s1c source/helper files; only s1c.c is changed.
- Removing the recovery LFO seed deliberately is a failing mutant: factory case 0 at the first real partial-fault span (span 11, 64 frames). The harness therefore observes historical LFO state at recoveries, not just an inaudible or flat route.
- Stock Pro linked with 3,332 B free app XIP (+816 bytes code vs its 4,148 B control), no pooled or static RAM delta, 27,392 B above the unchanged pool reserve. This is not sufficient to certify heavy performance.

## Native strict Pro, real wet #607
Same exact scene, board companions, digest-pinned emulator, 360 MHz and USB note schedule. Baseline is the joint 808+909 scheduling comparison branch, not the original compact stock-image receipt.

| Variant | Worst render | Completed | Stale | Late | Nonzero voice scratch words |
| --- | ---: | ---: | ---: | ---: | ---: |
| Joint without LFO extension | 19,952 µs | 345 | 40 | 41 | 0 |
| Exact stationary-control LFO worker | 17,782 µs | 343 | 42 | 43 | 561 |

The worker now renders this actual LFO-routed wet preset without removing LFO routing, but it only reduces worst time. It misses the deadline and regresses audio cadence. Do not adopt or publish it as a performance fix.

On the larger release-shaped source (input fixes and engine automation included), the combined three changes (808 prefix, 909 sampler, LFO worker) fit both models, with 2,132 B Pro and 2,124 B Elite XIP free and 27,464 B post-reserve pool headroom. Elite standard six-note heavy scene: 15,860 µs, 349/391, 40 stale / 41 late. Initial joined wet receipts from both boards used the solo helper by mistake and lack the transport-start event. They are excluded from the both-kits comparison. The correct wet replay uses replay-kits.sh, validates playback start, and retains the exact model companion and project inputs.

The Pro candidate's normal INIT heavy PCM was byte-identical to the joint control, and the cadence counts match, but peak regressed from 15,515 to 15,730 µs. With no notes injected, peak went from 11,813 to 11,875 µs. Both remain rejected for release.

A separate 2+4 variant changes only the fixed split-start option from 1 to 2; on Pro wet it reached 17,318 µs (3,156 B XIP free) with the same 42 stale / 43 late and 37 post-note misses. The focused state-equivalence fault tests also passed for 2+4. Neither division qualifies.

Corrected verified joined wet replays with actual kit transport on both boards:

| Model | Worst render | Completed | Stale | Late | Worker scratch |
| --- | ---: | ---: | ---: | ---: | ---: |
| Pro | 18,192 µs | 345/391 | 40 | 41 | 561 |
| Elite | 18,314 µs | 344/391 | 41 | 42 | 561 |

Transport Start was observed at 3,596 ms on both, with 61 clocks on Pro and 60 on Elite. The exact unmodified project loads the original preset with LCUT/LFENV=3 and produces nonzero taps in both active wet paths. The full mixed load, not a solo or altered-clock demo, remains unqualified. The positive transport witness passes both corrected runs and rejects the accidental solo replay.

The corrected both-kits joined control also ran at 20,394 µs (Pro) and 20,398 µs (Elite), each 336/391, 49 stale and 50 late. Compared on identical model controller/seed/emulator/project digests and byte-identical non-app NOR tail, the **combined** changes save 2,202 µs Pro and 2,084 µs Elite and reduce stale spans by 9 and 8, respectively. This is a true mixed-workload improvement but remains far over 10,809 µs. It cannot be attributed to the LFO extension alone because the combined image also changes 808 scheduling and 909 sampler state.
