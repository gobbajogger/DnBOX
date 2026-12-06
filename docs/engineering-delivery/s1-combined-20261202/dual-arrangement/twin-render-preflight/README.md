# Bench: identical dual Synth One render feasibility

This is an emulator-only observation of one Pro Room + grouped-noise image. There is no scheduling or production firmware change. The independent same-image DMA trace and raw DAC, RAM and emulated NOR bytes were identical with and without the observer.

| Workload | Full typed DSP and backing ranges equal at dispatch and real backend entry |
| --- | ---: |
| Dual #827, heavy arrangement | 257/257 spans |
| #657 + #900, heavy arrangement | 0/222 spans |
| Dual #900, authored live ARP | 230/230 spans, excluded from initial reuse design |

The observer records both separately owned runtime structs, validates and normalizes nine address-valued words, and separately checks the relevant Room, Delay and WAP ownership/ranges. It matches actual per-lane entry and frame counts, not just terminal snapshots. The observation window is 4.4–6.2 s in 8.5 s replays. These counts establish only a necessary condition: a later implementation must preserve all independent lane state, input/events, raw backend PCM, and ordered mixing on the same DAC half. ARP remains on the normal path.

## Critical path

With normal route 0x0a, both synths already run concurrently. A best-case static model removes only the published B-ready wait after ordered A mixing, summing max(0, bass_B - mix_3) across spans. Nothing else changes in that model. The worst observed 12.656 ms refill saves only 0.951 ms even with instantaneous B wait: **11.705 ms**, versus **10.809 ms**. In the 100 complete route-0x0a observations, 96 would still exceed the limit. This rules out retaining the same core placement and saving just that wait; it does not measure a new placement.

A separate experiment is warranted only if early execution of A against both kits saves enough time with zero-cost replay of A's checked backend output into the independently owned B state. Measure it first with the emulator, then charge real transfer, admission and acknowledgement, preserve same-half output, test both boards, and reject if guard or any refill failure remains. Test unlike, authored ARP, and selected-but-idle lanes on the normal route. No release or Nightly inference.
