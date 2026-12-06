# Isolated K2 on the late-refill-sensitive #715/#859 pair

Stock and the isolated analytical K2 edge predicate use the exact same reconstructed runner, production project, MIDI tape and model-specific image lineage, with the existing controller. Both placements on both boards verify full 6+6 with actual wet and both drums/BREAK before guard at frame 185344. This is the 8.5-second diagnostic, not the sustained one-minute stress.

| Board and order | First fully wet callback | Peak | Independent failed halves | Firmware late |
|---|---:|---:|---:|---:|
| Pro #715/#859 | 13.200 → 12.919 ms | 13.743 → 13.477 ms | 309 → 270 | 155 → 136 |
| Pro #859/#715 | 13.201 → 12.919 ms | 13.201 → 12.919 ms | 259 → 160 | 130 → 81 |
| Elite #715/#859 | 13.196 → 12.922 ms | 13.745 → 13.474 ms | 309 → 271 | 155 → 136 |
| Elite #859/#715 | 13.196 → 12.927 ms | 13.196 → 12.927 ms | 261 → 165 | 131 → 83 |

No added failing physical IDs in the forward order, with 39 Pro/38 Elite recoveries. Reverse has 26 Pro/24 Elite newly failed physical IDs and 125/120 recoveries. Neither candidate meets the release deadline. All four still miss their first full buffer at physical flip 363 and apply guard. The first PCM difference follows that miss (ordinal 601 forward, 373 reverse). No triangle patch or default change. The same candidate needs a sustained both-placement test, not comparison against unmatched editions.

[Pro comparison](pair10-k2-pro-comparison.jsonl) · [Elite comparison](pair10-k2-elite-comparison.jsonl)
