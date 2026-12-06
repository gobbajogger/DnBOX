# Room modulation tiles: wider Pro held screen

Matched 8.5 s Pro native-BLE/LLVM emulator comparison, radio off, #657 Lost in Space and #900 in both physical placements. Same image pair as the parent minute result; held six voices per lane with both kits, BREAK, Delay and Room. The fixture and twelve USB note-ons are paired; exact DMA chronology is verified independently.

| Presets A/B | Control → Room peak | Missed / scored | XRUN | Guard |
| --- | --- | --- | --- | --- |
| #657/#900 | 14.260 → 14.260 ms | 351 → 351 / 685 | 176 → 176 | on → on |
| #900/#657 | 14.781 → 14.241 ms | 351 → 351 / 685 | 176 → 176 | on → on |

Candidate PCM capture is byte-identical to the control within each placement; both captures already contain missed playback. The candidate DMA arm moves +31,925 trace ticks in both placements, so do not equate physical edge numbers with identical logical callbacks. Reverse placement buys 540 µs peak but does not save refills; the optimization is not a broad fix or a release pass. Release still requires ≤10.809 ms and zero independent misses, XRUN and guard on the agreed matrix. Retain the opt-in Room benchmark incumbent; no default, compiler, radio, guard, quality, latency, or shipping change.

Next causal screen: replay a fixed tape with the Room candidate held constant and change only core assignment. Compare 808+A versus 808+B, verify actual dispatch and eligibility, separate each core’s job time from the join wait and interrupt time, and match by callback/musical position. Compare full PCM and state; do not promote a route from peak timing alone.
