# Full-arrangement playback checkpoint

The selected continuation at `c3f6a389` has been restored as buildable five-peer source in `69a84bb1`. The follow-up source in `12ae36e8` combines the mixer, 909 tom, and Synth One experiments. Both Elite and Pro diagnostic builds linked. Real-time qualification is open.

The pinned native toolchain and original controller packages reproduced the archived virtual results at 360 MHz, 44.1 kHz stereo and 512 frames per DMA half. Each row below scores the same 612 DMA edges. The physical deadline is 11.605333 ms. Qualification also requires a peak of at most 10.809 ms and zero failed refills.

| Diagnostic | Peak (ms) | Failed refills |
| --- | ---: | ---: |
| Five-peer baseline, Elite held | 14.189 | 295 |
| Five-peer baseline, Pro held | 14.161 | 293 |
| Five-peer baseline, Elite and Pro live | 14.984 | 232 each |
| Elite live, cached Synth One insert coefficients | 15.029 | 227 |
| Elite live, re-render only after Synth One peer failure | 15.114 | 228 |
| Elite live, mixer scans and closed sends | 15.038 | 230 |
| Elite live, 909 tom partials | 15.365 | 230 |
| Elite live, mixer plus opt-in PI32 MAC experiment | 14.971 | 224 |
| Combined source, Elite live | 15.569 | 227 |
| Combined source, Pro live | 15.658 | 227 |

The mixer host comparison matched 50 output and state files across 17 scenarios. The 909 host comparison matched four buses and full kit state across two 23,280-block passes. The Synth One coefficient-cache comparison matched 10,786,292 bytes and passed the live delay edit suite. The physical test hosts were offline.

To build the source combination using the existing [reproduction fixture](README.md), start at this branch's tip and use the flags below. The branch already includes both source patches for the five-peer baseline. For an exact reference build, use source `69a84bb1` and the original five-peer flags.

```sh
d=docs/engineering-delivery/synth-one-realtime-handoff/guarded-dsp
python3 "$d/build-diagnostic.py" elite --flags "$d/continuation/checkpoint-flags.txt" --settings "$d/continuation/five-settings.json"
python3 "$d/build-diagnostic.py" pro --flags "$d/continuation/checkpoint-flags.txt" --settings "$d/continuation/five-settings.json"
```

The larger protected SRAM and hardware EQ trials are in progress. The combined eight-second live trials still miss the deadline. The combined held and sustained measurements are pending.
