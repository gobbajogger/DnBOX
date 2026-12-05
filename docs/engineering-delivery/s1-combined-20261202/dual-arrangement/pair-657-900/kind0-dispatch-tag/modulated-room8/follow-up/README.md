# Sustained Room measurement and grouped noise lookup

Diagnostic, not a release candidate. Building and passing a short
six-voice case does not qualify the 166-case release matrix.

## Sustained #827 dual Pro: same Room comparison

The prior Room+Delay and matched Delay-only ELFs were replayed for
24 seconds at +5 ms, with both bass lanes holding six notes, wet Room
and Delay, both kits hitting all 11 rows and all five BREAK loops
installed. No virtual NOR changes. Independent DMA scored 2,005 edges
per image.

| Profile | Peak ms | XRUN | Independent failed DMA | Guard |
| --- | ---: | ---: | ---: | ---: |
| Matched Delay-only | 12.926 | 740 | 1,477 | 1 |
| With eight-frame Room batching | 12.772 | 628 | 1,239 | 1 |

Long-run Room saves 154 µs of peak, 112 firmware XRUNs and 238 bad
refills on this exact tape but still fails. Dropped DAC output is not
sound-parity evidence.

## One noise modulator lookup per frame

The grouped generic render computes the same lane-noise LFO scalar
once before stepping the active voices. The lane LFO tick precedes the
voice kernel; voice control updates, shapes, envelopes and RNG draws
don't mutate LFO output or route. Prepared specializations still use
their original unity factor. Worker copies have their own state. RNG
advancement and order, velocity/noise gain order, filters, effects and
audio cadence are unchanged. No persistent cache or layout change.
Do not apply a per-note or cross-frame shortcut to the actual noise
signal.

Apply `one-frame-noise-lookup.patch` above the exact Room+Delay
reference, then compile the flag-on variant with `flags.txt` via
the same dual-arrangement build runner. A/B with the identical original
Room+Delay binary/fixture and zero newly added software DMA queue.

Pro: 84 B app flash remaining, 51,188 B permanent code, 84,816 B
delay-backed code, 688 B above the pool reserve and 6,992 relative
transfers checked. Same memory/code figures for Elite except 76 B
app flash free.

| Pro, 8.5 seconds phase zero | Room + Delay | And per-frame noise LFO |
| --- | ---: | ---: |
| Dual #827 | 12.791 ms / 139 XRUN | 12.656 ms / 107 XRUN |
| #657 + #900 | 12.895 ms / 153 XRUN | 12.884 ms / 154 XRUN |
| #827 + Chicago | 10.164 ms / 0 XRUN | 10.141 ms / 0 XRUN |

The dual #827 failure count improves from 277 to 212 of 669, but the
guard still activates. #657 + #900 is not an XRUN improvement despite
the slightly lower peak; its 306 failed DMA edges don't change. Clean
#827 + Chicago has zero guard, 0/671 independent failed refills, and
byte-identical DAC output.

On Elite dual #827, peak 12.765 → 12.679 ms, firmware underruns
138 → 106 and failed independent refills 275 → 212 of 669;
the guard still activated. Elite #827 + Chicago moved from 10.211
to 10.152 ms and stayed byte-identical with all three failure
counters at zero.

The wider host parity check captures the 470 B widen history, typed
Room and Delay recurrences and phaser state in addition to PCM, voice
and control state, both delay/Room arenas and RNG/LFO. It compares
906 factory programs and 11 directed edits, tails and aliased-plane
fallback. The same extended host check also passed on Delay-only
versus Room+Delay. No native whole-state or all-heavy-load parity
claim. The captured state is not a comparison of raw host pointers.
