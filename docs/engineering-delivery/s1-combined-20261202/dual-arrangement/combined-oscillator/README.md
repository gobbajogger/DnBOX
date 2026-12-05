# Combined band-limited shortcuts and broader release sentinels

The two oscillator shortcuts are disjoint at runtime: exact triangle-square
one-edge takes kind 0, and the general no-correction fast path can take
kinds 1/2. Neither triggers based on program number. Both native
layouts pass, with 1,116 / 1,124 B of application flash free,
50,236 B permanent copied code, 84,736 B lease-backed code, and
688 B above the required pool reserve. The full 906-entry audio,
dynamic voice, RNG and LFO host comparisons, and directed live edit
comparisons, matched exactly. No output latency or effect history changes.

### Broad timing

Stock vs the complete combined candidate (including the cold Delay
relocation). All full-arrangement cases still failed the 10.809 ms
release gate, and all shown raw overrun counts are from firmware,
not independent DMA edge counts.

| Presets A + B | Workload | Elite stock → combined, ms | Pro stock → combined, ms | Combined firmware overruns E/P |
| --- | --- | ---: | ---: | ---: |
| 827 + 827 | 12 held, band-limited low-pass | 16.385 → 15.256 | 16.404 → 15.295 | 176 / 176 |
| 827 + 867 | 12 held, low-pass + plain band-pass | 16.207 → 14.795 | 16.208 → 14.779 | 176 / 176 |
| 657 + 900 | 12 held, band-limited LP/BP | 15.744 → 14.800 | 15.726 → 14.798 | 176 / 176 |
| 291 + 291 | 12 held, band-limited high-pass | 15.398 → not tested | 15.406 → 14.767 | — / 176 |
| 620 + 900 | authored live high-/band-pass ARP | 15.431 → not tested | 15.425 → 15.098 | — / 166 |
| 900 + 900 | authored live band-pass ARP | 15.976 → not tested | 15.996 → 15.274 | — / 167 |
| 35 + 38 | authored live ARP control | 12.192 → 12.165 | 12.146 → 12.105 | 18 / 16 |

Stock 35+38 had 17 / 16 overruns; the combined patch goes one worse
on Elite even with a slightly lower absolute peak. No gate changed,
no case was released, no default behavior switched. The 900+900
end states prove six sounding ARP voices per lane, not six merely
held roots. The original 827 + 827 is still a tougher peak than
the old 460 + 867 even after the optimization.

The separate Pro attribution probe at 4900..4960 emulated ms found
the band-limited morph leaf at 12.66% / 11.57% of core windows on
stock dual 827, and 7.35% / 6.02% with the one-edge-only variant.
The remaining generic voice body is still about 12% of those
windows. These time-weighted sampling percentages do not establish
reclaimable wall-clock budget and are not release-witness samples.

### Scheduler test

For the specific stock peak in 827 + 867, the passive trace indicated
0x0B (both drums plus B) was the last peer route. The opt-in cap
changes 0x0B to 0x0A only for dual Synth One, keeping B placement
and ordered mix unchanged. It saved 0.213 / 0.211 ms on the
target, still 176 overruns on each board. On dual 827 it did not
improve the peak; authored 35+38 regressed from 17 / 16 to
114 / 114 overruns. Reject it, including as an unqualified
combination candidate. Changing schedules can harm the authored
paths even when a held chord's peak improves.

### Reproduce

Use the parent stock build and input generators at exact diagnostic
head. First apply the parent cold Delay relocation and then
blep-combined.patch plus blepcombo-flags.txt for the combo. The
sched-cap.patch trial instead applies directly to stock (no cold
patch), with schedcap-flags.txt. Stage the same pinned fixture,
use independent DMA witness and check-load.py to confirm actual
parts, rooms, delay, notes/ARP, all 11 rows of each drum kit and all
five BREAK loops. If reproducing paired host results, run
run.sh STOCK CANDIDATE exact-906.pack new-out-dir.

Next scope: extend the one-edge algebra to square/pulse/saw only
with exact non-overlap and original phase rounding, and then
reduce remaining per-voice control/envelope/filter work. Use
both LP and HP/BP representatives and verify live arp rather
than tuning just to one dense static chord.

### Native parity caveat

The full host comparison is bit-exact. In a separate two-sounding-voice
Pro arrangement with both drum kits and BREAK still on, both cold-only
and combined builds had zero independent DMA misses, but the firmware
guard activated once in each run. Captured DAC PCM differed; the guard
timing, native output, and input scheduling are not controlled by the
host proof. Do not treat this as native mixed-output parity. The
optional parity script prefixes its output directory with parity-,
and admits only one MIDI root per lane for case suffix -one.

The separate synth-only Pro control (one held key on each 827,
both native Delay/Room inserts, no drum or BREAK playback) was
**bit-identical at the native DAC** over the complete 8.5 s replay.
Peak was 6.554→6.358 ms, with 0 guard activations, 0 firmware
overruns and 0 independent misses over 669 scored halves on both.
The live load checks confirmed both held roots, all wet inserts,
and zero kit/BREAK peaks. This isolates an exact native Synth One
audio comparison. It does not explain or waive the mixed-scene
difference.
