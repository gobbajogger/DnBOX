# Gate-only triangle candidate does not generalize to #891/#317

Same stock controller, corrected Pro emulator, projects, taped events, and strict DMA scorer. K2-only versus the gate-only image from [the #826/#419 comparison](PAIR4-TRIANGLE-GATE.md). Verified both Bass orders at the exact fully wet frame 185344 before guard.

| Bass A/B | First full callback and peak | Independent missed refills | Firmware late | Added / recovered refill IDs |
|---|---:|---:|---:|---:|
| #891/#317 | 12.435 → 12.516 ms | 157 → 170 | 80 → 86 | 66 / 53 |
| #317/#891 | 12.366 → 12.449 ms | 91 → 146 | 47 → 73 | 99 / 44 |

First failure is e363 and guard is active in all runs; first PCM differences occur later, at halves 369 and 382. These are bulk deadline failures, not an assertion that every newly failing physical edge represents a slower musical frame. Do not promote the broad shortcut. The optimization benefit on #826/#419 is real but not safe across unlike presets. No defaults changed.

[Machine-readable comparison](unrelated-k2-triangle-gate-comparison.jsonl), SHA-256 `df2d4b3dfeddfda8c44eba77292e447200f7b751ea69622b19eaa3653a617052`. Candidate receipts: [forward](proof-bank-k2-triangle-gate-pro-891-317.json) and [reverse](proof-bank-k2-triangle-gate-pro-317-891.json).
