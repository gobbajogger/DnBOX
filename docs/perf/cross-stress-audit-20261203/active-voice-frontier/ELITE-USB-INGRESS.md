# Elite scalar clean-control: original USB ingress trace

This is an emulator-only causal diagnostic, not a firmware change or qualification waiver. The same two pinned Elite firmware images each reproduced their own short clean-control score, complete PCM digest/window, decompressed DMA and terminal RAM, previous MIDI event trace, and untouched NOR. The observer window was narrowed to 4404–4434 ms to avoid the earlier wide capture's overflow; it retained 337 canonical and 339 scalar records, with no drops. Both had zero independently failed refills / 671 scored, XRUNs and guard activations. The two PCM streams still differ from each other on the original note tape.

All times below use the same modeled ticks (2.88 GHz). An ACK is actual EP1 OUT acceptance, not the headless host's enqueue or the guest USB poll.

| MIDI note | Requested ms | Canonical USB ACK frame | Scalar USB ACK frame | Canonical render frame | Scalar render frame |
|---|---:|---:|---:|---:|---:|
| 48 | 4405 | 4406 | 4406 | 163840 | 163840 |
| 52 | 4408 | 4409 | 4410 | 163840 | 164352 |
| 55 | 4411 | 4412 | 4418 | 164352 | 164352 |
| 59 | 4414 | 4419 | 4418 | 164352 | 164352 |
| 62 | 4417 | 4419 | 4418 | 164352 | 164352 |
| 65 | 4420 | 4421 | 4421 | 164864 | 164864 |

Note 52 had no EP1 retry in either capture. Its headless send call moved from tick 12696423992 to 12698543504 (736 µs later) on the unchanged tape with a requested 4408 ms. Its ACK advanced from frame 4409 (12697920003) to 4410 (12700800022). The half-320 poll was at 12698709379 on canonical and 12698747073 on scalar, so this ACK moved from before the poll to after it. Scalar was already rendering at the intervening timer decisions and did not poll again until tick 12722339973 at half 321. The same note/velocity then reached the same Synth One part, visibly one 512-frame block later. Other notes can differ in ACK and retry grouping without changing their render frame.

The test establishes the event ordering that caused the sample alignment mismatch under the original replay. It does not establish what happens if both firmware images receive the same actual endpoint acceptance, or how real hardware behaves. A host-only alternate ingress fixture is in progress; no change to USB polling, note timing, thresholds or release defaults.
