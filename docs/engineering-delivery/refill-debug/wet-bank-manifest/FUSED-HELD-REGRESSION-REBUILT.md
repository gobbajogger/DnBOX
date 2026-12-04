# Longer held-pair falsifier after the strict emulator correction

This is a matched Pro emulator comparison, not hardware or release qualification. The old historical #867/#900 input runs unchanged for 13.2 seconds, with the same six held MIDI notes on each lane, legacy controller, fixture, and input tape. Both opt-in and stock firmware packages and ELFs match the pinned binaries in [the previous comparison](CORRECTED-FUSED-K0.md). The rebuilt strict runner has a separate SHA-256, `673ae8f6264f9d69b9b60994ed51a9a55cb48640b722b1e0e01798d9ce079f7e`. The first 498 physical halves of the long stock arm match the earlier short stock capture's PCM byte-for-byte; failed edge IDs before the endpoint also match. That is a behavioral cross-check, not a cross-runner timing comparison.

| Pro order | Peak refill | Independent failed halves | Firmware late | Guard |
| --- | ---: | ---: | ---: | ---: |
| #867/#900 | 12.651 → 12.685 ms | 525 → 570 of 1,074 | 265 → 288 | 1 → 1 |

No actual fully wet six-plus-six callback was observed before guard on either arm. This is a regression falsifier within an already failing arrangement, not bank coverage or a timing acceptance test. **Keep the optimization disabled by default.** The earlier #657/#900 recovery remains valid for its own exact comparison.

The first newly failed physical flip is e333 (stock 4,096 bytes ready, fused zero). At e332 the preceding buffer was complete in both arms, but callback 325 returned 7.534 µs before that flip on stock and 6.767 µs after it on fused. The callback for musical frame 166400 then starts immediately after e332 on stock but not until after e333 on fused. The next flip e334 is recovered in fused. First captured PCM difference is ordinal 334, after the already-present first incomplete flip at e320 and this first added miss. Archived e739 is incomplete with 2,048 bytes ready on both arms in this series. This localizes the first extra failure to the handoff at the prior deadline, not to a new amplitude change or a measured defect in the oscillator arithmetic. A stage observer is still needed to explain why callback 325 overran.

[Per-edge comparison](held-rebuilt-867-summary.jsonl) · [Exact stock](long-stock-867.json) · [Exact fused](long-fused-867.json) · [Independent scorer](score-rebuilt-held.py) · [Replay driver](launch-rebuilt-held.sh). The reverse-order run is separate.
