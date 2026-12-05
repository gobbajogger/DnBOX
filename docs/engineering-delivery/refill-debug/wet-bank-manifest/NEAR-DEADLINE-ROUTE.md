# One-span route swaps on both placements of a near-deadline pair

Natural mask 10 remains selected on every subspan of both targets. On Pro #17/#346 physical refill 369, the two 256-frame spans have 458/466 µs between stage 3 and peer stage 4; in reverse at refill 367, the 256/186/70-frame spans have 269/203/71 µs. Those gaps were a reason to test the other placement, not a promise that switching could save that time. The passive observer verified the schedule and exact witness prefixes; its cost-predictor rows were not enabled.

The same untouched Pro firmware, preset project and input tape were compared in each order, using one strict 5.5-second diagnostic runner. The sole intervention is mask 10→6 on the first 256-frame span of the identified callback. Later spans execute their natural route. Both target callbacks already had guard applied; this is not fresh pre-guard discovery or a release benchmark.

| Bass A/B | Target | Target render natural → alternate | Target bytes at flip | Total missed refills, 411 scored |
|---|---:|---:|---:|---:|
| #17/#346 | 369 | 11.804 → 11.796 ms | 2,048 → 2,048 | 34 → 28 |
| #346/#17 | 367 | 11.697 → 11.853 ms | 2,048 → 2,048 | 36 → 36 |

The target miss remains in each placement. Forward recovers 12 later physical refills and adds six. At the first recovery, physical e383 represents the same start frame 190976 in both runs, with 2,272 bytes ready originally and 4,096 after the intervention. Completion moves from 22.038 µs late to 16.780 µs early. The first differing PCM half is 385, after the first change in refill outcome. Later physical IDs do not always represent the same musical frame; specifically, the newly missed e389–391 no longer carry the original frame assignments. Reverse keeps the same PCM and the exact same missed IDs but makes the target callback 156 µs slower. Both target callback end lane signatures match their respective controls. The results do not support a blanket route change or establish an audio regression independent of missed refills. No scheduler, firmware, voice, latency, or guard defaults changed.

[Matched DMA and callback receipt](near-route-counterfactual.jsonl) · [Passive stage evidence](near-deadline-routes.jsonl) · [Scoped emulator patch](near-route-counterfactual.patch.txt)
