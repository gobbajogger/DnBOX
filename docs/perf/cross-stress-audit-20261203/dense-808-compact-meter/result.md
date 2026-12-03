# Compact 808 meter fold paired diagnostic

The prior 808 meter experiment's two-copy settled loop overflowed the
pinned dense Pro build by 24 bytes. One direct caller already always
requested measurement. This variant removes the duplicate settled loop
and magic measurement flag. It returns the peak of the existing raw
buffer during the stereo accumulation; the caller then sets meter
state after restoring its previous right-channel pointer. The common
branch preserves multiply/add and send order. Ramping, driven, mono,
and other nonadmitted paths retain the original separate scan.

Exact host old/new raw state and audio hash both at O0 and O2, including
muted/ramping effects and split paths; 26,597 fused admissions in each
candidate run. Selected target Pro application links normally under all
same constraints with 36 bytes XIP free vs 84 baseline (48 added bytes),
and the 688-byte margin above pool reserve remains unchanged. The
isolated source copy uses lexical compiler paths to resolve the local
symlink overlay; that host build adapter is not a firmware change.

Strict emulator with same #656/#627 project records and tape per pair,
instrument and sample regions checked:
- Dense: 15.079 to 14.971 ms (-108 us).
- Held without overlay: 13.788 to 13.703 ms (-85 us).
- In both pairs, exact entire captured DAC PCM and relative DMA cadence,
  same 352/669 failed edges (zero new and zero recovered), 176 XRUNs,
  one guard; six actual terminal roots per lane and same configured effects.
- Absolute DMA start changed by 15,990 emulator eighth-ticks (~5.55 us);
  board/phase/tape and relative cadence are matched. This comparison
  cannot prove release-quality audio from already failing captures.
- Virtual NOR unchanged. Only Pro here. No default or release change.
  Preserve as a real but small composable candidate, not a big fix.
