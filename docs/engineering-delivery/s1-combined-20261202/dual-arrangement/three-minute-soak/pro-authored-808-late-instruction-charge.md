# Actual authored late peak: instruction attribution

Pinned stock and fused Pro one-minute replays, callback 4895, jobs 24474/24476/24478, spans 88/168/256; 0x0A throughout. Both charged replays reproduced each original run's entire DMA trace, exact PCM hash and all MIDI dispatch. Stock and fused callbacks were separated by 603 ms and lie on opposite sides of pitch-bend resets. Do not equate state from render ordinal alone.

| Modeled attributed instruction time (µs) | Stock | Fused |
|---|---:|---:|
| Core 0 total | 11,294.382 | 12,105.246 |
| Core 1 total | 9,820.551 | 9,811.219 |
| Core 0 generic voice loop | 3,471.522 | 3,436.411 |
| Core 0 generic slow envelope | 0.000 | 306.681 |
| Core 0 Room finish | 644.064 | 864.683 |
| Core 0 phaser runner | 0.000 | 86.756 |
| Core 0 exp | 0.236 | 40.671 |
| Core 0 exp2 | 17.510 | 54.026 |
| Core 1 tom tick + generic and fused span wrappers | 228.110 | 203.198 |

Core 0's modeled instruction charge rose 810.864 µs at this callback, while Core 1 is flat. There is about 25 µs less attributed Core 1 tom work, but the work behind the late Bass A publication differs. Focus on the specific envelope, Room and linked FX work newly exercised; do not conclude that the tom change slowed the voice recurrence, that all extra math has one caller, or that the stock build handles the opposite state at the same cost. Modeled charge excludes bus stalls and idle; two cores' totals are not elapsed time and cannot be summed as potential savings.

Verified output SHA-256 stock `a857f1b621f79060980b25e5fb46d0da84a3669e67f7b25d375bb55830befbdd`, fused `48002d6da6ab7e0881acb906cd7cb471615efa91da4d7798544d6bfe9cc7e493`. Observer `aa70b57fe76fd9f2a854ae6e0b3dd775f1df254ad5570987a5bc615c7a0b4588`. Original run release gate still fails. Next: use retained per-PC rows to identify reachable state branches and first valid exact candidate before another native change.
