# Elite #827/#627: duplicate oscillator guard experiment

The isolated build skips a second equivalent edge-admission check on the packed square-to-pulse path and still calls the original correction when needed. The all-906 and directed live-edit host hashes matched the baseline. The native frozen relink changed only `original/s1c.o`, and the project, MIDI tape, preset/sample regions and playback window were unchanged. Native correction and caller were both in the copied code island.

| | Baseline | Isolated candidate |
|---|---:|---:|
| Peak | 12.920 ms | 12.954 ms |
| Active misses / 5170 | 4588 | 4632 |
| Firmware XRUNs | 2301 | 2323 |
| Guard | 1 | 1 |
| Active misses per 15 s | 1165 / 1134 / 1124 / 1165 | 1175 / 1141 / 1149 / 1167 |

**Regression.** The same independent scorer validated the capture and counted 44 additional misses; each 15-second bin worsened. The tweak is not enabled. Code increased by 96 bytes, the generic voice routine by 84 bytes. 688 bytes of XIP free, unchanged 688 bytes of RAM pool margin. Neither image passes 10.809 ms/zero-dropout gate.

The initial DMA arm moved by −482 ticks (~0.17 µs), with the same geometry. Joining by arm-relative physical edge yields 335 new/291 recovered misses, not a phase-locked comparison of logical callbacks. Active-byte fingerprints first diverge at e329 (both fail, 3736 vs 2048 bytes); first newly failed physical edge e331. Do not equate exact host DSP parity with live PCM when deadlines and render phases differ. Investigation should compare matched work ingress, not assume a single source branch explains all 44.

ELF `4a1b826c8f0f72292751b76e9340961f183b17fc35060cc2e16a87568013d352`; NOR `10fbe25d2e534a7c93c8810cd43799dbf7e2dfabd62e4ae0ea3f3328bc77ce79`; DMA `3c7647aeb5e7d6ff674e8cc490d6fd5101c0aa308e0c4071dd2a0202f2706b03`; report `223ab81da02f66606453129348e3b4b4679fdd354f5eaedabe8bde518d8be7fc`.

Next independent probe: shrink actual waveform correction work, not only the admission check. For narrow positive bandwidth, no more than one of three corrections can be active. A host arithmetic oracle matched 3,147,020 edge/random cases; full source integration, native measurement, authored ARP and both-board regression tests remain.
