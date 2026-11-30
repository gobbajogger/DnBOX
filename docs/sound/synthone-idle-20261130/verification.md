# Synth One idle CPU fix — verification

The fix reduces complete idle audio-callback cost by about **60% for INIT** and
**72% for factory program 0** on both Elite and Pro in the strict 360 MHz native
emulator. It also returns the engine to the idle path after a played note's
effect memories settle, eliminating the permanent subnormal-residue stall.

Production source is committed as `0b906ca25fa07c0e96c54f43e82fc23945719f52` on
`lane/sound-synthone-idle-20261130`, based on delivery commit
`2743ed2dd109fb4ae555466b6134ef437923bef7`. The production change is confined to
`firmware/src/dsp/s1c/s1c.c`, SHA-256
`47829f6291290fe999226ee2c0b969bd8259f2a9f5b11544b8f308ddfb6086f6`.
Later validation commits add tests and evidence without changing that source.

## What changed

The existing silent-advance path incorrectly rejected most legal factory
configurations. The fix admits blank signal paths with full-rate or stereo
delay, autopan, phaser, the legal crush-clock range, other filter types, and
masked reverb history. Parameter smoothing, modulation phases, effect cursors,
and event processing continue in their original order.

After a note, tiny floating-point filter, phaser, and compressor memories could
remain nonzero forever despite zero output. The fix validates all voice,
ownership, control, history, and decoded-buffer conditions before clearing only
nonzero IEEE binary32 subnormals. Normal values, including `FLT_MIN`, retain the
ordinary renderer; there is no tail timeout. A normal compressor detector can
therefore keep processing after PCM has rounded to zero, until its own decay
reaches the strict threshold.

## Measured native result

These are complete 512-frame callback means, expressed against the nominal
11,609 microsecond deadline. The cold fixture selects Synth One A and Chicago B,
with transport stopped and no notes. The post-note fixture uses the same USB
note-on at 2 seconds and note-off at 3 seconds in both compared runs.

| Case | Before | Fixed | Callback-work reduction |
| --- | ---: | ---: | ---: |
| Elite, INIT | 3,311.22 µs / 28.52% | 1,312.75 µs / 11.31% | 60.35% |
| Pro, INIT | 3,311.76 µs / 28.53% | 1,313.43 µs / 11.31% | 60.34% |
| Elite, factory 0 | 4,938.11 µs / 42.54% | 1,384.92 µs / 11.93% | 71.95% |
| Pro, factory 0 | 4,938.76 µs / 42.54% | 1,385.63 µs / 11.94% | 71.94% |
| Elite, factory 0 after release | 5,065.43 µs / 43.63% | 1,378.36 µs / 11.87% | 72.79% |

Cold comparisons use the original delivery baseline. The post-note comparison
uses the preceding cold-only fix, which still had the subnormal stall. The
post-note scoring window is 30–32.96 seconds. Callbacks stayed below 2 ms from
about 22.563 seconds, or 19.563 seconds after release; the earlier normal
detector decay remained intact. All 2,782 post-note DMA refills passed, with no reboot,
crash, or late callback. Its entire **5,701,632-byte native PCM capture** matches
the cold-only checkpoint byte-for-byte. See the [final native receipts](native/final/README.md).

An independent [native RAM review](native-state-review/README.md) also verifies
the complete cold runtime part and effect buffers against the original baseline,
after normalizing two immutable table-pointer relocations. In the post-note
comparison, exactly 26 signal-memory words change from subnormal values to zero;
every other compared runtime byte, clock, parameter, cursor, and buffer matches.

Both native images fit: Elite is 552,652 bytes with 20 bytes of XIP remaining;
Pro is 552,644 bytes with 28 bytes remaining. The complete fix adds **60 bytes
of flash and no RAM**. Data/BSS remain 99,248 bytes; pool margin above the 8 KiB
reserve remains 688 bytes. Flash headroom is tight and must be rechecked when
combining further changes.

## Regression and review evidence

All **eight focused checks pass** at the production commit, using the recorded
shipping DSP flags for the whole-engine test. The installed factory matrix
covers **906 presets plus INIT**, all with audible wake-up, and **512 directed
signed-zero/control-boundary cases**. Its complete cold-idle audio, DSP-state,
and effect-buffer snapshots match the ordinary renderer. Both production owners,
queued notes, sustain/release, audible tails, arp rests, exact event positions,
and restart also pass. See [final host results](host-final/result.json).

The settled-tail regression compares six authentic states from INIT and factory
programs 0 and 517, each with authored and dry effects. The candidate loads the
ordinary renderer's state without test-side cleanup. Every case enters idle and
wakes audibly; float output, both PCM scales, control/voice/clock state, and effect
buffers remain byte-identical through 8,514 idle and 45,408 subsequent note/release
frames. The intentionally cleared signal memories are excluded from that state
comparison. Synthetic checks cover 276 subnormal admissions, 483 normal/nonfinite
rejections, and nine live-buffer/ownership gates, including failed-guard immutability.

Native testing caught an intermediate relocation defect that the host could not:
the new helper remained in flash while its callers were copied into RAM. Both
calls now use the existing absolute flash-entry wrapper. A dedicated native
audit fails on the intermediate ELF and passes both corrected model ELFs. The
failed capture is preserved, and the corrected native checks were rerun. See
[independent review](independent-review.md) and the [native audit](native-audit/README.md).

## Broader-suite and measurement limits

The ordinary suite finished with **496 passed, 63 failed, and 2 optional checks
not run**. Every failure is attributed: 30 baseline assertion/fixture/timing
failures, 21 LeakSanitizer runtime failures, six missing historical inputs, and
six missing dependencies. Source changed during later portions of that run, so
it is a diagnostic inventory; the separate focused run verifies the final fix.
The [complete inventory](host-suite/README.md) preserves all failures and baseline
receipts. This is not a claim of a fully passing release suite.

Performance numbers come from the native emulator, not a physical keyboard or a
populated heavy scene. Controlled host comparisons establish audio identity;
the native post-note capture additionally establishes identity to the cold-only
checkpoint. An exploratory USB comparison between the original baseline and the
cold-only build had an unresolved audible PCM mismatch and is not an identity
claim; its evidence is retained in the native packet.

## Reviewable patch

[Synth-One-idle-CPU-fix.patch](Synth-One-idle-CPU-fix.patch) contains the production
change and regression tests against the stated delivery baseline. Detailed
reproduction commands and design notes are in [README.md](README.md). The source
branch and test builds are local review artifacts; this work has not published
a firmware release or written to a device.
