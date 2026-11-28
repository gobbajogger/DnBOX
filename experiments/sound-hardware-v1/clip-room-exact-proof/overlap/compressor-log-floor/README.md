# Synth One conservative compressor log floor

Diagnostic only, not selected for firmware. Control is the exact full-cycle sine/lazy overlap Pro build at pinned input base e00f689d, with the matching stage recipe. The independent forced-wet arm uses the existing six-held-voice wet fixture and is compared only against its own unmodified wet control. Strict 360 MHz, six independently held Synth One notes on B, both 808 and 909 playing. No other behavior or deadline changed.

Instrumented preflight first: at completed half ordinal 304, positive-detector logarithms safely skipped by the current 0.25 cutoff would be 543 of 645 with the stock fixture and 553 of 640 forced wet. In half 305 counts were 294 of 640 and 256 of 640 respectively. Instrumented timing is not used for acceptance. Counts are aggregate: once per real quarter-rate compressor call, separate from warm gain-state statistics.

The candidate folds the detector comparison into the existing positive-detector guard. Coefficient preparation selects an exact binary32 power of two only when the rounded dB product is at or below the knob threshold; zero otherwise keeps the old path. Original detector, smoothing, quarter-rate schedule, clamping to positive zero and gain updates are unchanged. It composes after the full-cycle sine patch. The O2 host arithmetic proof spans thresholds around power-of-two seams, signed zero, in-range and out-of-range values, arbitrary bounded input bit patterns and warm detector/gain state. The paired full renderer checks all 694 available factory programs plus INIT and a deliberately wet INIT with live compressor edits. The authored Pad and Organ get extended tails. This is candidate-vs-reference compact engine equivalence, not new original-app audio parity.

| Native uninstrumented pair | Base | Candidate | Completed halves | Stale spans | Free app XIP before / after |
| --- | ---:| ---:| ---:| ---:| ---:|
| Stock both kits | 15,430 µs | 15,472 µs | 341 / 341 | 49 / 49 | 4,372 / 4,292 B |
| Forced wet both kits | 15,920 µs | 15,736 µs | 340 / 340 | 49 / 49 | 4,260 / 4,180 B |

Reproduce on a fresh pinned checkout: put the desired invocation of this folder’s prepare-build.sh immediately before the MODEL build line in a scratch copy of overlap/build-overlap.sh, then run overlap/sine-work/build-variants.sh with pro table. Use replay-kits.sh and receipt.py as in adjacent proofs. For the no-panel comparison, insert FM1_BENCH_KEYS= immediately after env -i in replay-solo.sh. Run this folder’s check-lazy.sh against the control and candidate source trees with WORK_SPLIT_START=1 WORK_TILE=112.

Pool margin unchanged at 27,392 B above the unchanged 8,192 B reserve. Heavy scene PCM timestamps/bytes vary with missed deadlines; exact host state is the audio equivalence proof. Forced wet saves 184 µs, standard regresses 42 µs, and neither restores any missing audio. No release or Nightly update. Keep the current full-cycle build as comparator.

The forced-wet solo default-panel replay completed all 391 halves with no stale span on either build. It differs at five early PCM frames before the intended held notes. Replayed with the default panel events explicitly disabled: all 233,823 stereo frames matched exactly, 391/391 with no stale spans; 10,458 µs control and 10,464 µs candidate. This does not establish loaded-scene parity or close the deadline gap.
