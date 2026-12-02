# 24-second full-arrangement replay

Production firmware and build settings are unchanged from `4906844a9680919af4de234dc3bb02ab4e7709c7`. Strict 360 MHz checked refills, not host wall-clock speed. Each replay confirmed all eleven tracks in each of 909 and 808 triggered (both masks 0x7ff), with three live held voices on each Synth One lane (notes 48, 52, 55). BREAK and the mixer-effects send were configured in the saved project. Compare within the same runner.

| Selectors and phase | Board | Peak block | DMA edges checked | Failed edges / firmware xruns | Overload guard |
| --- | --- | ---: | ---: | ---: | ---: |
| 607 + 518, 0 ms | Elite | 9,686 µs | 2,004 | 0 / 0 | 0 |
| 607 + 518, 0 ms | Pro | 9,668 µs | 2,004 | 0 / 0 | 0 |
| 867 + 460, +5 ms | Elite | 11,446 µs | 2,005 | 0 / 0 | 1 |
| 867 + 460, +5 ms | Pro | 11,447 µs | 2,005 | 0 / 0 | 1 |

The DAC hashes match across boards for each corresponding test. The harder pair is still over the 10,909 µs target and causes one overload guard activation on each board. No release qualification or hardware test. A separate 12-voice 607 + 518 test on the earlier no-BP candidate still recorded two firmware xruns on Elite (three on the baseline) in 8.5 s, and is not qualified.

The independent DMA witness's 10 library and 2 front-end tests pass. Neither reducing the phase-pipeline frequency (24 to 48 samples) nor widening the dual-lane reverse 808 split was kept. Allowing an additional planner split exceeded XIP by 64 B on Elite. Combining this DSP version with the 11%-idle compressor candidate also exceeded available XIP. Keep the two Git lines separate pending additional size and peak-work savings. Idle: DnBOX PR #1036 at `00c4730858aec0f38a6051d4a6e17eb4a8eecb88`.
