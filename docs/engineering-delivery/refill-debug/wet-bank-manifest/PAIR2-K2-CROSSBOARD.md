# K2-only oscillator edge check on #863/#637, both boards and placements

Use [the independently verified stock profile](PAIR2-WET-COST.md) and the existing isolated [K2 nearest-edge candidate](K2-ANALYTICAL-NEAREST.md), **not** either pure-triangle change. The 8.5-second strict emulator replays use the exact projects, input tapes and legacy controller. Both lanes reach six sounding roots, and both Delay and Room are active on each lane at the same fully wet frame 184832 before guard; drums and BREAK remain active.

| Board and Bass A/B | First full callback | Peak | Independent missed refills | Firmware late |
|---|---:|---:|---:|---:|
| Pro #863/#637 | 13.029 → 12.843 ms | 13.042 → 12.843 ms | 297 → 268 | 149 → 134 |
| Pro #637/#863 | 12.503 → 12.510 ms | 12.503 → 12.524 ms | 254 → 233 | 128 → 118 |
| Elite #863/#637 | 13.042 → 12.814 ms | 13.042 → 12.814 ms | 298 → 264 | 149 → 132 |
| Elite #637/#863 | 12.504 → 12.509 ms | 12.504 → 12.541 ms | 254 → 234 | 128 → 119 |

The candidate reduces total missed refills by 20–34 but does not remove the first failed physical edge (362) or guard. The reverse peak is slightly slower on both boards. Forward adds 3 failed IDs each and recovers 32/37; reverse adds 20 each and recovers 41/40. At all newly failing physical IDs, the original musical frame is found at another candidate flip with the same start and end lane signatures and guard. Some moved buffers still fail: do not relabel all physical misses as benign or assume every matched frame is faster. First differing PCM half is 372 forward or 406 reverse, after e362 on both boards. Earlier host all-bank parity is separate from real-time PCM captured after a missed refill.

No production default changed. Advance the isolated candidate to further unlike-preset stress, not the rejected triangle stack; qualification must still check both placements, timing, audio and independent refills rather than just a best-order peak.

[Pro comparison](pair2-k2-pro-comparison.jsonl) · [Elite comparison](pair2-k2-elite-comparison.jsonl) · [Physical-to-musical frame scorer](score-pair2-k2-new-edges.py).
