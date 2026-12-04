# S1 one-minute stress preset and path coverage

This is a diagnostic test, not a factory preset, shipped setting, or proof of on-device maximum load. The host uses the real S1 frontend and compact DSP but stubs the peer worker. It does not run the full arranger, production MIDI routing, DMA, or the authored engine arpeggiator.

## Host tests

- `run-host.sh SOURCE PACK FLAGS OUT`: 60 guest-audio-equivalent seconds at 44.1 kHz. The first 36 s sweep legal control ranges through the production setter, with held/retriggered notes and staggered edits. The next 20 s stack heavy settings with six voices: FM, noise and sub, Delay, Room, phaser and widen, all three filters, both BLEP states, varied routing and oscillator mixes. The last 4 s stop notes and preserve release/wet work. Dense filter/BLEP settings are read back; PCM must be finite and non-silent. The retired oversampling slot is a derived pitch value and is never written. Changes in the target array are not a claim every control is consumed by this particular renderer. Some targets belong to the app-layer sequencing path.
- `run-bank.sh BASE CANDIDATE PACK FLAGS OUT`: reproduces the existing all-906-preset bank script and 13 selected live-edit cases under matching host flags; hashes streamed PCM, voice state, RNG and LFO state. An exact optimization should compare equal. A non-exact candidate needs a separate audio comparison on clean, aligned renders; this parity result alone is not an audibility judgment.
- `S1_TEST_COVERAGE=1 bash run-host.sh ...` enables GCC profiling. From the output directory, run `gcov -j -b stress-stress_patch.gcno`. Coverage instruments only the test image, not release firmware. Do not use instrumented timings to rank presets.

## Verified starting readings

Uses pack SHA-256 `d5e003e878ab46d6051d6cff16be557fbdfde7fccaa9255e4217bb5ffb51fa43`, restored stock-SRAM opt-in flags, and the same source on both sides for A/A. Under the stress fixture: 2,646,000 audio frames, 149/149 writable varying targets changed, six filter/BLEP mix modes, 3,445 dense blocks with six sounding voices, zero nonfinite PCM samples. All 906-preset and 13-case live-edit A/A hashes repeat exactly. This establishes the harness, not an optimization win.

Conditional coverage shows why a single stress preset is not enough. The first sweep executed 61.01% of the compiled `s1c.c` source lines and took 42.26% of compiler-reported branch outcomes. It entered the generic voice, cold oscillator fallback, wet Room and Delay routines; prepared voice entry was **zero**, including on the separate bank/edit A/A (prepared poly blocks were zero). No native peer or DMA coverage is claimed. Threshold proofs need to exercise *both* allowed and rejected paths, with evidence rather than assuming preset shape.

## Next acceptance layers

| Group | Required additional witness |
| --- | --- |
| Oscillators and modulation | All reachable morph kinds, positive and zero morph, BLEP quiet and near wrap/half/one-eighth edges, moving morphs, FM and noise routes and pitch crossings. Assert positive admission and edge fallback separately. |
| Voice and envelope | Live mono/poly, attack/decay/release and retrigger; prepared, generic grouped/serial, and adaptive control admission and fallbacks. Use directed threshold cases where a real bank does not supply the state. |
| Time effects | Delay retime across a nonzero tail, live Room modulation, phaser bypass and active, widen states, compressor changes and silent-tail rejects. Verify actual branch/work and audible tails. |
| Native full arrangement | Run both lane orders on each board model with 12 sounding voices in the dense section, kits, Chicago, BREAK, full tails and normal route; exercise app-owned clock and authored ARP separately. Measure independent DMA and compare matching musical frames. |

The current native one-minute bend/wheel/sustain/retrigger tape is a separate benchmark, not this all-controls stimulus. To port the stress stimulus, verify the typed editor/real UI ingress and accepted readback for each applied control. Do not fake editor acceptance with arbitrary RAM writes. Hold the most expensive *measured* compatible settings at stable plateaus and search nearby combinations. There is no global maximum proof from setting knobs to their upper bounds. Above all verify no audible playback gaps, and report deadline failures, guard action and peak headroom separately against the existing release gate.

### Directed prepared admission and fall back

`S1_DIRECTED_PREPARED=1 bash run-host.sh SOURCE PACK FLAGS FRESH_OUT` is a separate host unit scenario. It initializes the smoother at valid held targets, renders six active voices through the prepared low-cut path for 40 blocks, then turns bandlimiting on while they are held. The next block must reject that specialized renderer while retaining all six voices and finite output. This passed. Do not count it as natural activation by the 60-second stress preset or the bank, or as native worker coverage.
