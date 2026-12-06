# First all-bank workload pilot: #002 and #900

The 906-entry host inventory is not a timed firmware sweep. Sending six notes produced six sounding voices for 522 factory presets and only one for 384. This pilot independently checks the actual load rather than counting sent notes.

Both stock images use source `313404e9a8bc0fc3f62d8a0bd7da49c1cf2807d2`, JieLi 20260730.1, AC79 V1.2.14 and the unchanged legacy controller. Pro ELF `78d78c273765823e4708ab6aa0a609685f69da1f091dc0ecd9fb146296e5dbf8`; Elite ELF `de79f6736422b6e25736062d9df0267f1ff33c8067684cb4e4bd1e7da8e42f57`. The Pro and Elite observer binaries were rebuilt separately from the same pinned public emulator source; their results are not a board-only A/B.

The production-save stress fixtures use direct held MIDI, not authored ARP. #002 changes only MONO off, Room on with mix 30/127, and Delay on with its original mix. The stress image is intentionally different from the stock preset, not a firmware or preset-bank edit. #900 keeps original synthesis and FX targets but its ARP is disabled for direct held stress. Project SHA-256 forward `c8189418833e9327cf66e0ef3cda1150d89db46ef634b3b76cd845d4accf5d3e` and mirror `d5bd3a3f574439aec5de4649dc7b9530cf97a896fee41cb2f94cecb4d2a5fa15`. The same projects and ordered MIDI tapes were used on both models.

| Model and order | Whole-capture peak | Independent missed refills | Firmware XRUN | Guard |
|---|---:|---:|---:|---:|
| Pro #002 / #900 | 11.895 ms | 25 / 496 | 13 | 1 |
| Pro #900 / #002 | 11.901 ms | 27 / 496 | 14 | 1 |
| Elite #002 / #900 | 11.897 ms | 26 / 496 | 14 | 1 |
| Elite #900 / #002 | 11.898 ms | 27 / 496 | 14 | 1 |

The 6.500 s captures verify actual preset IDs, six gated sounding roots per lane, enabled and nonzero Room and Delay returns, both kit hit masks and active BREAK at the terminal sample. Each had one uninterrupted independent DMA epoch, 498 traced halves and 496 scored, live SRAM generic renderer, no recorded crash and no NOR writes. Those denominators cover the whole capture; notes start at about 4.4 s. A 4.580 s snapshot saw zero Delay return in the stress fixtures and does not qualify as wet. Do not infer continuous simultaneous heavy load, audible hardware dropouts, new same-work misses from shifted edges, or a pass. Every run fails the unchanged 10.809 ms, zero independent misses/XRUN/guard gate.

The lighter direct-held control is not a factory-ARP test because it disables #900 ARP. Keep separate runs for untouched factory voicing, FX and ARP. Before broad screening, require a witnessed contiguous load window and report its callback counts and timings separately from capture totals. Pairing 906 presets into 453 unlike pairs, both orders on both models, gives 1,812 rows per profile for position coverage, not exhaustive pair coverage. Keep a resumable evidence ledger and retest costly outliers against additional peers.

No runtime defaults, hardware, Nightly or release changes.
