# Smaller generic voice call path, improved but still failing

The otherwise isolated `DNBOX_DIAG_S1_INLINE_OSC_PAIR=1` compiles
the complete generic oscillator pair directly into its sole caller.
No waveform, interpolation, RNG, effects, voice-count, guard, or
placement policies were changed. Both stock host PCM/state digests
matched under directed live edits and all 906 presets. In the
native images the separate osc_pair symbol is gone. The diagnostic
layout checker only adjusts this symbol expectation; it still
decodes and validates every relative branch and the RAM limits.

Phase-zero strict 8.5-second twelve-held-voice tests:

| Scene | Elite | Pro |
|---|---:|---:|
| #867 + #900 | 13.391 → 13.236 ms | 13.376 → 12.978 ms |
| #657 + #900 | 13.257 ms (new image only) | 13.358 → 13.219 ms |

#867 + #900 still reports 174 firmware XRUNs, 347 failed DMA edges
and one guard on each board. #657 + #900 reports 175 XRUNs, 350
failed DMA edges and one guard per board. Warm load proofs show the
12 intended held voices, 11 rows of each kit, full wet settings and
BREAK with five loops. No virtual NOR writes. Since count/timing of
underruns changed, the raw guarded DAC need not match the baseline;
it is not a general native parity result. The unguarded Elite #900 +
Chicago control was bit-identical at 10.528 ms with 0/671 failed
refills, no XRUN and no guard. XIP free 428 Elite / 436 Pro;
688 B above the pool reserve both. No queue or added audio latency.

Separately tested `DNBOX_DIAG_S1_KR_QUIET_PAIR=1`: compute both
oscillators' existing conservative edge exclusion once per generic
control interval while morph controls are fixed. Exact host digests
match on the same bank and live edits; 151,798 bank and 8,447 directed
voice samples actually take the path. Pro #867 + #900 13.376→13.301
ms (same DAC, identical 176/352 counts); #657 + #900 13.358→13.288
ms (still 176 XRUNs, 351 independent bad edges), #657 + Chicago
10.923→10.920 ms (still guarded, zero misses). No promotion. Adding
both flags failed the unchanged permanent code limit on Pro.
The fix needs more measured inner-path savings, not bigger buffers
or lower gates.
