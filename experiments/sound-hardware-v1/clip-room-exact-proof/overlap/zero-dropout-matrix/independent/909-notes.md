# 909 register recurrence and integer cymbal playback trials

Independent 909 experiments against the existing full-cycle-sine isolated Pro comparator. Nothing here changes scheduler, Synth One, user controls, sample source, sends, or qualification.

* sampler scalar: sample phase and IMA decoder history live in scalar loop state, write back once.
* snare scalar: SD phase, pitch/envelope and noise-filter recurrence live in local loop state, write back once.
* unity sampler: guarded unshaped, integer-aligned 1:1 playback decodes precisely the same samples and omits only the zero-fraction lerp. The extra decoded sample and final sample behavior remain intact. Other pitches and drive take the unchanged loop.

Each passed existing differential kit fixture at -O0 and -O2: 23,280 varied blocks and 3,003,501 frames each, bitwise on all four buses plus all 7,648 mutable kit state bytes (immutable pointers projected). Strict native comparisons use simultaneous sequenced 808 / 909 and six physical-equivalent MIDI note gates; a 909-only run with empty MIDI diagnoses the local effect. Native PCM digests can differ once timing breaches move; bitwise DSP comparison is the host differential.

The targeted 1:1 sampler comparison also forces CH/OH/crash/ride through the final valid sample and then padding; 24,358 blocks and 3,135,332 frames match at both optimization levels. Native baseline final RAM shows all four cymbals used 1.01097548x tuning and 0.85 drive, not eligible for the 1:1/no-drive shortcut in this fixture. Do not change fixture controls to activate it.

| Candidate | Heavy peak / stale / halves | 909 only no-note peak / stale / halves | XIP free |
|---|---:|---:|---:|
| Pinned full sine | 15430 µs / 49 / 341 | 12452 µs / 22 / 368 | 4372 B |
| Sampler scalar | 15418 µs / 49 / 341 | 12400 µs / 16 / 374 | 4388 B |
| Snare scalar | 16069 µs / 49 / 340 | 12754 µs / 29 / 360 | 3860 B |
| Unity unshaped | 16164 µs / 49 / 340 | 12562 µs / 28 / 362 | 3716 B |

Pool raw free remains 35,584 B. None meets the stock-clock heavy gate (zero stale/late and ≤10,809 µs); no change selected for integration. The 12 µs scalar change is only ~0.078% heavy improvement and no fewer bad buffers; 909-only 6 fewer stale spans does not imply full-mix support. The other two worsen the full mix. All measurements Pro, no Elite claim and no release.

Apply one patch to the full-sine proof composition before the build step, preserving its baseline math/lib and stock replay. The provided host test compiles the unmodified scalar comparator (save firmware/src/dsp/drum909.c as ../out/base.c in an isolated composition tree) against the selected patch; the repeat with explicit final/overrun test was run for unity.
