# V3 oscillator 2 span selection: diagnostic only

The production defaults and pinned V3 reference are unchanged. Apply
[V3 source and flags](UNIFIED-V3-RECONSTRUCT.patch.txt) to the pinned source
first, then [the opt-in leaf patch](V3-OSC2-SPAN-LEAF.patch.txt) and add
`-DDNBOX_DIAG_S1_OSC2_SPAN=1` to the matched diagnostic build. This patch is
an experiment, not a supported firmware profile. It does not depend on the
earlier inline OSC2 experiment.

## Why this variant exists

The previous inline shortcut improved the quiet-oscillator pair but added
~143/152 µs per core to the generic body of a pair that never admitted it.
The new selector checks exact +0 target, smoothed value and next smoother
result once per sequencer-free span. A cached mode bit sends eligible voices
to a guarded leaf in flash. Other voices retain the ordinary oscillator
math. The eligible leaf still checks local finite bounds, advances phase
and preserves MAC order. The extra whole grouped kernel and the outlined
SRAM leaf did not fit; no Delay capacity or protected placement was traded.

Focused host comparisons matched PCM and scored voice, LFO/RNG and wet state
for all 906 bank entries and 16 directed live-edit cases. Bank/admission runs
verified 689,835 leaf bypasses and the live-edit supplement another 19,092.
These are not native timings. Both native builds retain a 158,400-byte Delay
ring and unchanged RAM partition sizes; remaining application flash is 536
bytes on Pro and 528 bytes on Elite.

## Matched 396 MHz emulator replays

8.5 seconds, 671 independently scored refills per arm; two Synth One lanes,
six active voices each, wet FX, both percussion kits and BREAK. Same input
fixture and MIDI tape within each row. Guard remained active in every arm.

| Model and lane order | V3 → leaf missed refills | V3 → leaf peak | V3 → leaf firmware late |
|---|---:|---:|---:|
| Pro #303/#649 | 65 → 56 | 12.244 → 12.241 ms | 33 → 29 |
| Elite #303/#649 | 61 → 55 | 12.258 → 12.248 ms | 32 → 28 |
| Pro #715/#859 | 137 → 2 | 12.254 → 11.695 ms | 69 → 1 |
| Pro #859/#715 | 4 → 0 | 11.783 → 11.236 ms | 2 → 0 |

The new variant restores all 4,096 bytes at the exact #303/#649 musical
frame 207360 that failed under the inline shortcut. This does not imply
all other edge IDs improved: on Pro #303/#649 the new arm had 13 new and
22 recovered physical edge sequences; later sequence IDs are not necessarily
the same musical frames. On Pro #715/#859 two failed flips start at a single
late rendered refill, logical frame 222208: 2,048 bytes ready at flip 435
and no valid refill at the following flip. The inline variant completes that
same logical frame at 11.448 ms; this leaf takes 11.695 ms. Both are above
the 10.809 ms target. The native cause still needs a matched trace.

| Model | ELF SHA-256 | Raw FWSC SHA-256 |
|---|---|---|
| Pro | `b99a0903d283dfc8a236eab719594fe8e3a524fe3e8c00ff7aaff2a2c5e2537a` | `60c397b03a3963782c4cdb3b7e9e2af1f7fa1727cae1bc45787c37e807c3abf0` |
| Elite | `5861611e55155fba9fd45ff676732e965423e6e067a76ea20660747d318a1430` | `c382273456d6878aa7a5af353e445b7acd54e7c83501fe6d0e918fd40fd5ce62` |

No release or hardware qualification. The one-minute heavy cases, Elite
mirror and active pairs, full-bank native timing and on-device checks are
not established here.
