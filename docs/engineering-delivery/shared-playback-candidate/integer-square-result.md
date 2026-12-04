# Exact square-to-pulse integer phase fast path

The first oscillator work-removal pass replaces the quiet kind-1 shape's unsigned phase conversion and two-state waveform arithmetic by its three exact possible values. The rounded-float thresholds have unsigned RN-even preimages `0x1ffffff0` and `0x7fffffc0`. Keep the original edge-calculation path near all relevant BLEP discontinuities and advance the exact same phase word. This is not a new wavetable, bandwidth reduction, lower sample rate, shortened tail, approximation or second voice wrapper. The diagnostic remains opt-in.

Both current full-bank and edited host PCM/state digests are byte-identical with 906-program coverage. Source/test bench fits stock-stack Pro at 550,600 B (+608 B app over the same grouping placement); no new persistent state.

| Held pair | Group+Room control → integer square | Active misses |
| --- | ---: | ---: |
| #867/#900 | 13.517 → 13.355 ms | 350/353 both |
| #900/#867 | 13.430 → 13.412 ms | 350/353 both |

Guard and XRUN counts remain unchanged. Candidate arm ticks shift; don't equate exactly paired half IDs. Reverse PCM matches in the damaged capture; forward capture differs and isn't a clean audibility test. Retain the measured gain in the optional shared profile, and retest after combining with the already adopted authored 808 prefix and any later scheduling candidate. This optimization does not fix release or all presets. Keep the existing Bluetooth stack. Phaser recurrence and stable route arithmetic are separate substantial work targets; no savings credited without measurement.
