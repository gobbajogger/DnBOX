# Exact inline Synth One half-float delay codec (not a release fix)

Apply the opt-in patch on the packed oscillator + fixed poly glide experiments with `DNBOX_DIAG_S1_XL_H16_INLINE=1` and the existing flags. The private bit codec is shared with the existing wrappers and the Widen path. Sample precision, line length, wrap, write-before-read, interpolation and feedback are unchanged. The host route test goes red before the helpers exist. At O0 and O2 it compares all 65,536 decode words, 1,000,018 encode inputs and 163,840 full ring/state transitions including same-cell writes, fractional and multi-wrap taps, signed zero, denormals, extremes, NaN encodings and saturation. Use `python3 -B check.py <baseline-s1c-dir> <patched-s1c-dir>`.

The packed Pro #627 first guard charged 417.067 µs to `xl_tick` and 144.000 µs to its encode/decode helpers. There are 1,536 line ticks per refill, each doing one encode and two decodes. Native Pro disassembly confirms three calls eliminated, retaining the same push/pop of seven words without other SP use in this leaf.

| Strict 8.5 s scene | Prior glide | Inline delay |
|---|---:|---:|
| Pro #627 + Chicago peak | 11.133 ms | 10.964 ms |
| Elite #627 + Chicago peak | 11.124 ms | 10.979 ms |
| #627 + Chicago XRUN / failed DMA / guard (each model) | 0 / 0 of 671 / 1 | 0 / 0 of 671 / 1 |
| Pro dual #827 peak / XRUN / failed DMA / guard | 12.850 / 148 / 294 of 669 / 1 | 12.848 / 151 / 301 of 669 / 1 |

Same-image guard observers match their own ordinary DAC/DMA/RAM/NOR outputs on both models. First instantaneous guard moves from half 340 to 350 (~116 ms later), 10.991→10.809 ms Pro and 10.969→10.805 Elite. The release ceiling is 10.809 ms *and* no guard, so even the newly first triggering block does not pass. Pro and Elite candidate PCM match one another, not the baseline. First DAC16 difference index 352,162 (byte 704,325 one-based) falls after the prior guard and before the candidate guard, consistent with changed timing of real 808 tail reduction rather than codec math. This does not prove isolated native codec exactness after guard or authorize promotion.

Native ELFs: Pro `d0a0b78284be5c1b403c93273958296246a9e638303054545f45bf16dfc1daa5` (132 B XIP free); Elite `c58bcfd885ee4a046bd220e57489de3c99d8702d6960024bd23130b620a3e775` (124 B XIP free). Both keep 688 B above pool reserve, 51,148 B permanent + 84,816 B delay-backed code, no audio queue, all 6,984 relative-transfer checks. Do not enable by default: targeted savings are 145–169 µs, but both #627 measurements still exceed the bar and Pro dual #827 regresses in independent failed edges.

## Separate rejected dual #827 Room shortcut

The same exact earlier packed Pro ELF `1adb2958555d3bb0051d951a8a7831c4683bc369f01a397c5360a008cf3d4712` produced edge 376 costs (packop-0-8500). Both end-of-capture Room BFP exponent arrays reach zero sentinel −128 with stale mantissas. That is misleading for the failing refill: **1,024 exponent checks and 1,024 executed committed mantissa loads per core** (4 taps × 256 Room updates). The sentinel return branches before the loads. Charged base sections are 140.375 µs read/LP and 236.867 µs network+commit per core. `room-peak-check.py` checks the raw replay hash and normalizes permanent-code SRAM PCs. A dormant zero-tag advance has zero admissions here. This does not prove every decoded magnitude nonzero; zero tags must still be handled where storage leaves stale mantissas. No Room code change attempted.
