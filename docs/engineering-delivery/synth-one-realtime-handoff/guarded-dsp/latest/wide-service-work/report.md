# Cost of the 45,032-byte protected renderer

The Elite 360 MHz full-arrangement capture retains six Synth One voices on program 518 with Delay and Room, both 11-row kits and their authored tails, Chicago and BREAK. It uses the 922-event control tape plus six live USB note-ons. The physical deadline is 11.605333 ms per 512 stereo frames. This diagnostic has 209 failed DMA refills among 614. Its global mix delay uses the experimental packed buffer that separately failed a high-feedback tail test.

The worst callback starts at 7,914.762 ms and takes 15.487 ms. A second observation of the same image instruments both renderers and their native wait loops. The DMA trace, captured stereo stream, final RAM and final flash all match the original uninstrumented run byte for byte. [Observed wait addresses](map.py) · [Replay](capture.sh) · [Comparisons](replay.log)

| Service exclusive of measured waits | Main core ms | Peer core ms |
|---|---:|---:|
| Synth One voices, postprocessing and worker | 7.468 | 1.839 |
| 808 | 0.998 | 4.131 |
| 909 | 0.000 | 4.223 |
| Remaining bass backend, principally Chicago | 2.803 | 0.000 |
| Global effects | 0.344 | 0.339 |
| Final master | 0.915 | 0.000 |
| Remaining audio work | 2.222 | 0.446 |
| TIMER5 interrupt | 0.579 | 0.000 |
| **Total** | **15.330** | **10.977** |

The current service adds to 26.307 core-ms against a two-core physical budget of 23.211. A cost-free perfect split of this work takes 13.153 ms. Across the 117 completed callbacks starting after 5.5 seconds, the actual mean is 12.642 ms and the perfectly balanced mean is 11.195 ms. Forty-five of the 117 still exceed the physical deadline after this balancing. The model counts the peer's job instruction service and cache stalls and deducts polling on both processors, including the upper-voice publication and backpressure windows. It restores the main-core TIMER5 service even when nested in an observed wait. The estimates assume free migration and fixed observed service costs. [Reducer](budget.py) · [All callback measurements](per-half.json) · [Peak and means](budget.log)

Removing the remaining modeled XIP stalls as well as assuming free rebalancing still takes about 12.10 ms in the worst callback. Its wide placement already limits the peer's measured XIP stalls to about 0.20 ms. The corresponding sustained mean is about 10.63 ms. These counterfactuals price the captured instructions. Changes to the DSP can change their number. [XIP and instruction service](charge.log) · [Counterfactual calculation](charge.py)

## Native worker variants

One candidate moves five voices to the peer and leaves one on the main core. The previous 16-frame tiles would occupy 5,348 B in the existing 5,120 B workspace. Eight-frame tiles reduce this to 5,028 B and use the ordinary two-slot recovery protocol. The original 2/4 partition uses 4,852 B. [Native target layout](split-layout.log)

The second candidate runs all six dry voices on the peer after its drum jobs retire. The main core keeps the time-ordered LFOs, noise clock, stereo Delay and Room. The peer publishes the dry sum in the original slot order. The two 16-frame snapshots retain every mutable voice byte, with the unchanged owner frequency and velocity remaining in place. The native split object uses 5,108 B in the original workspace. If publication or a peer fails, the owner uses its last complete snapshot and resumes the serial renderer. On program 518, an ASan/UBSan pthread comparison matches 13,379 wet stereo frames and all owner, delay and Room state under seven injected peer failures. A second run matches another 13,379 wet stereo frames and state during cutoff and resonance edits, retrigger and release. [Mutual exclusion and state test](host/check-library.c) · [Fault injection](host/whole-result.log) · [Control edits](host/whole-edits.log) · [Native target layout](whole-layout.log)
