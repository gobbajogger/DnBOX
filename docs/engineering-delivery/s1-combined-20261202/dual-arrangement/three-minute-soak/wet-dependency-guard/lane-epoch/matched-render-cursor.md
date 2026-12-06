# Controller-matched render-cursor comparison

Both arms use Pro #867/#900, identical MIDI tape and the same embedded Bluetooth-controller image. A physical flip gap is not enough: at flip 416, wet completed 4096 B and packed completed 2048 B, but capture windows covered different render-half indices. The instrumentation independently reverified each full DMA and timed MIDI prefix through flip 418. A second wet capture reverified through flip 390 and exposes the same render-half indices as the packed window.

| Render half | Spans (both) | Wet elapsed | Packed elapsed | C1 split, wet → packed |
|---|---|---:|---:|---|
| 367 | 256 + 256 | 10.965 ms | 11.499 ms | 808 + Bass B → 808 + Bass A |
| 368 | 16 + 240 + 256 | 12.194 ms | 12.637 ms | 808 + Bass B → 808 + Bass A |

This matches the render cursor and span geometry, not the work assignment or full DSP state. The packed callbacks start about 336.6 ms later in guest wall time (wet 5180.714/5192.319, packed 5517.300/5528.900 ms). Do not attribute the full 534/442 µs elapsed differences to oscillator instructions. The planner uses recorded job costs and admits either bass lane beside the 808. The observed selection does not yet identify which prior cost or external event moved the choice.

Terminal cached tags are #867 0/4 and #900 3/5 in both verified captures. The packed optimization specializes tags 0/2 only. Thus in those native snapshots three of four lane oscillators still use generic shape math while the renderer pays the extra column traversal. This establishes opportunity coverage at the snapshot, not a census of every callback. The rewrite remains off.

Pins: wet flip-416 trace 3fe3b7dd18aa919a2526a6aff3eb25c1ba6bfaed14b9a3fac2f41a3ec6579beb; packed flip-416 trace f8119bfd8c8a196ce5af782ccd231246a197b98a4fe41f704463ffbfcb9e07e9; wet rewind trace 61323bfc5a0b45b299def96d5974c4d089f287a0ae3b298da5ce09daedcd2ae8. Trace hash here identifies the verified observer JSON, not the raw DMA stream. No release or hardware evidence.
