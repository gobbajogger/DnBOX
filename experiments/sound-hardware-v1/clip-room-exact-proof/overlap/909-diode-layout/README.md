# 909 fixed-drive arithmetic and layout trials

Full-cycle sine/lazy split reference on application e00f689d, no diagnostic timer hooks, Pro at 360 MHz on the unchanged strict ba83317a emulator. All three alternatives are **rejected**. No changes to controls, synth effects, audio reserve, system clock or guards. No installer promotion.

| Build | Both kits + 6 held / stale | Both kits, no notes / stale | 909 only, no notes / stale | App XIP free |
|---|---:|---:|---:|---:|
| Exact control | 15,430 µs / 49 | 12,963 µs / 24 | 12,452 µs / 22 | 4,372 B |
| Separate rounded slope table | 15,530 µs / 49 | 12,999 µs / 29 | 12,510 µs / 26 | 3,300 B |
| Adjacent start/slope pairs | 16,106 µs / 50 | 13,121 µs / 31 | 12,563 µs / 31 | 2,308 B |
| 32-byte text alignment for the 909 TU only | 16,214 µs / 49 | 12,954 µs / 30 | 12,484 µs / 28 | 3,748 B |

The first two store the already-rounded difference of the two exact binary32 lookup samples. They preserve the original interpolation multiply, addition, phase rounding, sign bit, and output scale. The paired table trades XIP for neighboring reads. Each matched all 75,497,473 reachable rounded phase values for both fixed drives on the host. Each also matched 23,280 blocks and 3,003,501 samples on all four 909 buses plus all mutable kit state at -O0 and -O2 (only immutable sample addresses projected). This is equivalence to the reference compact 909, not the original app. The layout-only trial left the algorithm unchanged. Its 909 section moved as well as aligning, so this is not a clean estimate of cache-line padding in isolation.

Both table modes and alignment have no additional ordinary or pool RAM cost. All replays used real sequence start, no writes to emulated project NOR during replay, no skipped cycles. Held fixture records six actual gated Synth One voices. No-note suites explicitly used MIDI empty and all six gates inactive. Differences in output tape after dropouts are not an A/B proof of native PCM equivalence. The unchanged build remains the fast point on the required mixed case, still outside 10,809 µs and zero dropouts.

## Reproduce

Build a clean Pro source using the sibling sine-work/build-variants.sh table path. Copy firmware, ELF, and its prepared firmware/src/dsp/drum909.c before applying a trial. Use build-pro.sh SOURCE slope|pair|align on separately prepared copies, with the checked SDK/toolchain. The table generator derives exact float literals from the built x0x_drum_tables.h; reproduced the archived table byte-for-byte. For whole-kit host compare set BASE_909 to the captured base source and run check-kit.sh SOURCE. For phase witness, compile check-drives.c with the same include paths as check-kit.sh, -DDNBOX_D9_DIODE_TABLE=1 or 2, and x0x_param.c plus -lm. Finally use the same seed/controller and replay recipes; select kit 0 for 909 only and kit 2 for both. No measurements support adopting these three options.
