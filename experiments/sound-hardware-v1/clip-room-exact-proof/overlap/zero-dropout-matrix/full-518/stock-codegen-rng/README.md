# Guarded #518: stock compiler and noise-jump diagnostic, Pro only

The effective s1c build uses **-O3**, not -O2 despite the name ORIGINAL_SYNTH_O2_UNITS. A later override selects -O3 for s1c/s1u when S1C is enabled. The actual compiler arguments show AC79 single-precision instructions, -fno-fast-math, -ffp-contract=off and LTO. The unchanged image rebuild matched the previous guarded ELF, package and captured PCM by SHA256.

| Single change on guarded Pro | Worst µs | Firmware late | Repeated spans | Completed services | XIP free |
| --- | ---: | ---: | ---: | ---: | ---: |
| Stock -O3 with LTO | 20,795 | 171 | 170 | 444 | 1,220 B |
| Guarded exact 2+4 RNG affine skip | 20,693 | 171 | 170 | 444 | 1,108 B |
| Same compiler, only s1c.c at -O2 | 21,395 | 171 | 170 | 444 | 2,244 B |
| Same compiler, only s1c.c as ordinary -O3 ELF (no LTO on this unit) | 21,015 | 174 | 174 | 440 | 904 B |

All full-mix replays used the same pinned 360 MHz runner, six actual held notes, both kits, Chicago, BREAK, and active Synth One effects. The non-LTO object links with the stock runtime, but the image misses the 1,024 B app margin, is slower and repeats more. Linking one such object does not establish compatibility with a different compiler. Names in the native ELF change due to inlining; s1c at -O2 made voice_run_kr 2,680 B versus 3,878 B, without improving the real-time outcome. The 1,024 B savings may be useful for later fit work, not a reason to regress speed now. No alternative compiler was downloaded or run.

The integer jump preserves the original 32-bit LCG stream on complete skip groups; all other stages and ranges use the existing sequential rule. Actual helper comparison verified 688,128 checks across masks, partial ranges, seeds and zero/nonzero noise. Threaded host differential verified 184,864 exact stereo frames and full state including seven injected failure modes. Heavy native PCM differs across variants, so math proof does not qualify loaded native output. The jump moved peak by only 102 µs and removed no repeats. Do not stack these estimates or select any change for the baseline.

Reproduce from 1291a1a13c870340d4294b364d498d42c0c1c7f8, composing the guarded BREAK route and half-wave initialized-RAM table as in ram-sine-and-break-route. Run build-instrumented.py with the composed source on PYTHONPATH using the stock toolchain, Pro model and the standard diagnostic flags, set RECEIPT to a directory for flag output. For the LCG variant only, apply rng-jump.patch and EXTRA=-DDNBOX_S1_RNG_JUMP24=1. For the other variants keep source unmodified and set S1_OPT=2 or S1_OPT=obj. Replay independently on the existing full-518 harness. None qualifies for an installable image; no installer or production changes.
