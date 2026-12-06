# Room and Phaser dependency guard: Elite held cross-check

## Result: improvement, not a release pass

Same one-minute Elite #827 / #627 held full-arrangement tape, 6+6 roots, Delay and Room enabled on both lanes, 909 and 808 triggers and five BREAKs. The wet-specific gate from [the Pro experiment](README.md) is the only DSP change; the prior release cache, peer prefix and tom experiments were not combined.

| Signal | Exact stock control | Wet guard v2 |
| --- | ---: | ---: |
| Peak callback | 12.920 ms | 12.457 ms |
| Active-window independent missed refills (of 5,170) | 4,588 | 2,871 |
| Whole-trace independent failed refills (of 5,494 scored) | 4,592 | 2,875 |
| Firmware XRUN counter | 2,301 | 1,449 |
| Guard activations | 1 | 1 |
| Active misses by 15 s | 1165 / 1134 / 1124 / 1165 | 740 / 707 / 737 / 687 |

37.4% fewer active-window misses and 463 µs better peak. Still 1.648 ms above 10.809 ms. No zero-dropout, full-matrix, native end-to-end audio parity, or hardware claim. The PCM hashes differ; this is a same-input timing comparison, not identical realized audio on two dropping runs.

## Evidence

Stock native S1 object was byte-identical to the exact-flag rebuild. Only candidate S1 object changed. Elite links with 432 B app XIP spare and 688 B above pool reserve. Same 256-event input tape (SHA-256 `76ad23e7a61bf438c0e39b177d47b533e961270308f8a65023850b928bf1b2be`). Verified live lane configuration and terminal control state. Strict no-skip emulator; independently re-scored raw DMA with actual ELF abuf geometry, full continuity, RAM hash and all four active windows. Both runs reported zero emulated NOR erases/programs; the candidate verified unchanged NOR and its sole stderr item was the final ephemeral NOR save warning (not a physical write).

- Stock report: `4eb8eb2d57cd1d33f0966bc9bb3f6c652db804aa3d32b15a3dab8c09101bd418`
- Candidate report: `eedb11cde27c72752c0fa617f20aaff4f0260e270f474a19b2d403aed6f310be`
- Candidate ELF: `932a7335f32d46d746f4752519a1dee773b1d75e11139486092fa78d15578c82`
- Candidate FWSC: `7e02a338af6facc2b2c96cae29168ef9eb04b3ecab62d2eb725bf889c7cca483`
- Candidate DMA: `d9238c2ee83bd5ae6386d4d33b672af528d6eaa4ad12bab125a23dcfbddcf6ae`
- Candidate RAM: `ea778867da1c41d93be9fe5c2c0b1360ca484040c04bb67f05948cdaf1789cdc`
- Candidate NOR: `ebc508665e791ec90a0a9c0a497c452317e220d87844c55510f4275671da36ff`

Next: identify the worst remaining callback on the candidate Pro held tape with a passive, exact full-witness replay, then charge the matched musical workload. The three paired measurements justify retaining the guard as an experiment, not promoting it or changing the release gate.
