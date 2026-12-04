# Oscillator lane-epoch candidate

Prototype only; [the patch](lane-epoch-k01.patch) applies on top of the wet dependency experiment, not main. This is separate from the earlier regressing placement experiment.

For grouped generic voices, update all active envelopes and voice controls in slot order, then evaluate the two oscillator columns with one shared waveform dispatch per oscillator column. For the plain triangle and square/pulse modes, select the specialized column once instead of processing the original general mode chain for every voice. Keep the general renderer for the other shapes and all band-limited edge decisions. Finish in the original slot order with the original post-oscillator DSP, RNG order, voice summation and per-operation float rounding. Singular generic output preserves its raw term, including signed zero. Prepared voices keep their original sequence.

The wider fully inlined attempt exceeded flash and audio hot memory. Sharing a single no-inline, non-unrolled column shrank the emitted shape logic; limiting specialization to two modes closed the hot-memory budget. The main generic symbol plus shared column is 0xd6c bytes vs 0xd6e in the wet control. Pro direct native link leaves the original 440 B app XIP, unchanged hot/delay boundaries and 688 B above pool reserve. Frozen input manifest differs only at s1c.o; this is not layered on the earlier cold-edge relocation. Host compact serial bank (all 906 presets) and directed live-edit PCM/normalized-state emission matched bit for bit. Native cross-core sound equivalence, stress timing and qualification are not established by that host test.

- Exact Pro ELF: `6302a754bcb06570d0d3874eadbe59397df4a649cc04f9dd542fcfeefb11c0c7`
- Pro package: `699f0142988b514d2e32f8fb24fc227d6934c2e11a1cabdbc71b677db5f6cf55`
- Emulator held #867/#900 NOR: `4229372bff28637dd012a45d9091392e78f9c6e7150c6cd277fa64d3f11dcf63`
- Host bank stream signature: `2188c4a7da76d160df12aca4ca0da1eff3b5685180a6581a3865d15e83ecf563`
- Host directed stream signature: `608b1a8ae9eba3230342ed79f4b82ba5440bf9cf4d05c5b333a065d2e54e5d93`

Next qualification step: full one-minute native held Pro replay against the pinned wet baseline. The first attempt was interrupted before a complete witness; no timing result from the partial run.
