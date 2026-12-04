# A scene-independent 909 scheduling rule

A passive predictor trace with exact per-order stock PCM, DMA and RAM showed that the scheduler did prefer the faster 909 placement at forward frame 173,312: predicted cost 5.324→5.117 ms, a 3.89% improvement. The existing 6.25% stickiness blocks that switch. In reverse the predicted benefit is 11.22% (5.350→4.750 ms), and the stock scheduler does switch.

The diagnostic makes the existing native comparison require a 3.125% improvement only when the candidate differs from current by the 909 bit alone; all other comparisons, activity filtering and plan commits remain stock. It has **no sample, frame, preset or lane identity filter**. On the same Elite firmware image, this produces one earlier change per order:

| Elite factory #002/#900, 6.5 s | Peak, stock → rule | DMA misses /496 | XRUN | Guard |
| --- | ---: | ---: | ---: | ---: |
| #900 in Bass B | 12.112 → 11.513 ms | 9 → 0 | 5 → 0 | 1 → 1 |
| #900 in Bass A | 11.444 → 10.902 ms | 0 → 0 | 0 → 0 | 1 → 1 |

The forward PCM and DMA prefix through edge 339 and reverse prefix through edge 329 are exact within each order. Forward policy PCM matches the successful bounded intervention byte-for-byte over the complete run. Both exact input and output NOR images match their controls. This is an emulator comparison on the exact firmware image, not evidence for the linked production implementation, a heavy six-plus-six workload, all presets or hardware. Peak and guard still fail the release gate; reverse remains 93 µs over the 10.809 ms target.

Apply the predictor patch after the exact-image callback, stage, single-909 and bounded-window patches. Rebuild and run launch-predictor.sh for both observed lanes with FM1_DNBOX_909_TRACE_COST=1, then verify-predictor.py. For the policy run, apply policy-909.patch on top, rebuild and use launch-policy.sh with FM1_DNBOX_909_HYSTERESIS=1 on both lanes, then verify-route-policy.py. Neither run sets the frame-based override flags. Both strict test builds passed ten DMA tests. Exact policy executable SHA-256 2ab5b22eb34b833b872888768cb75e551b94d21fdee79f93aa1bc300a2ae07fa. Predictor receipt sha256 6d4b931560088dbec5fac2f363d4502611be464cf3eec4de66e1c4abea9f9ac5; policy receipt caaa01587de26d0e771cd63cc323a328233d6af6376b34abf14040f2f7122756.
