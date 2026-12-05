# Where exact oscillator reuse does and does not occur

Source pin `58f3773842aed308fdeb91615b38ae3c55d4619f`. Host observation only; no firmware change and no playback timing claim. This tests eligibility for removing work, not the sound quality of a different synthesizer.

## Results

The unedited held fixture tests #867, #900, #657, #656, #627 and #827 independently. Each uses the requested six note pitches, no parameter edits or direct oscillator seeding, and a 256-frame render. The separate 906-preset catalog fixture deliberately sweeps wave morph and other controls, so do not equate its waveform histogram with the unedited held fixture or the native full arrangement.

| Observation | 6 held presets | 906-preset edited catalog |
| --- | ---: | ---: |
| Generic voice samples | 984,576 | 9,360,943 |
| Same raw waveform inputs within an oscillator pair | 0 | 190,339 |
| Zero volume on oscillator 1 / 2 | 0 / 0 | 470,557 / 1,099,261 |
| FM samples with active modulation calculation | 984,576 | 4,590,690 |
| FM samples repeating all previous slot-local phase/frequency/index inputs | 0 | 0 |
| FM samples with repeated frequency and modulation-index controls only | 861,504 | 4,142,193 |

The two oscillator phases traverse separately, so a held frequency/index is not grounds to cache the FM result. The carrier and modulator phases are equal on only 72 of the 984,576 observed held samples. No claim is made about shared inputs across simultaneously rendered lanes; this observer checks within the voice and sequentially within a slot.

The unedited #867 was plain on both oscillators throughout; #900, #657, #656, #627 and #827 were band-limited throughout. #900 had 2,108/3,134 edge opportunities out of 165,888 evaluations for each oscillator (1.27%/1.89%). An edge opportunity here means a strict source-operand comparison at the base wrap or a relevant duty-cycle edge, not any physical DMA edge. These are isolated host profiles; actual wave kind and edge polarity can differ under the full native project and live controls. Use the full alternative route, not a phase-blind lookup or a fixed preset ID.

Vendor Pi32 r3 `-O2 -ffp-contract=off` confirmed dynamic FM division lowers to one `r0 = r0 / r1 (f)` instruction. In the archived calibrated model at `joakimeriksson/fm1-emu@d4afcda318d3e66decfc51bf6e24b2272f6bc86b`, a float divide is charged 21 eighth-cycles. Even removing 3,072 such operations entirely is only **22.4 µs of modeled base instruction charge per core** at 360 MHz, excluding memory/stalls. A reciprocal multiply is not equivalent (see [the previous real-input counterexample](../../../refinement/README.md)); a true correcting FMA compiles as library calls on this target. Do not spend a performance iteration on the divide alone.

## Verification and reproduction

Both observers only add counters. The catalog raw PCM/typed state digest matches the pinned unobserved catalog digest `a310794e290bd70265c33469d0986aaf49f4da1d3dbf0368df606f15bebfd553`. The held raw PCM/typed state digest matches its separate uninstrumented control `8fea425f083f3ff6aed22a4039e00684b2445999f0e51153e3e27c15d5a03206`. Asserted all 906 preset rows, six held rows, nested counts, and each histogram sum. The exact archived preset-pack hash is `d5e003e878ab46d6051d6cff16be557fbdfde7fccaa9255e4217bb5ffb51fa43`.

- Prepare a disposable `base/` pinned source and `fixture/` directory. From [the preceding checkpoint](../exact-control-reuse/README.md), copy `check-with-coverage.c`, `generic-outline-flags.txt`, and reconstruct `s1-906.pack`. Copy the scripts and C harnesses in this directory into `fixture/`.
- On the unmodified copy run `bash fixture/run.sh "$PWD" held-control`. Then run `python3 -B fixture/instrument.py` exactly once; it creates `meter.c` and inserts host-only counters into the copied firmware source. Run `bash fixture/run.sh "$PWD" held-meter` and `bash fixture/run.sh "$PWD" meter`. Compare the hashes before running `python3 -B fixture/summarize.py meter.log held-meter.log`.
- Passive native next: collect by actual worst callback, split into per-core waveform body, FM/control and frame glue, after checking identical observation replays (PCM, independent DMA, terminal RAM and NOR). Concentrate on unhidden waveform dispatch/state traffic, where changing the per-voice work could benefit both routes together. No further arithmetic cache qualifies from this result alone.
