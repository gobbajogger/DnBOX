# Repeated 909 move eliminates the short-run refill failures

The prior one-callback intervention only postponed the first miss. Here the same exact Elite image shifts the 909 off the hot core whenever the stock route is 6 and a whole 256-frame subspan lands inside the bounded region 173,312…178,944. Fourteen interventions occurred; no preset, clock, guard, firmware code, output buffering or NOR changes. Tape and DMA/PCM prefix up to edge 339 are exact, as are callback observations in that prefix. The single-intervention negative control fails this test because it has no follow-through.

| #900 in Bass B, 6.5-second Elite factory replay | Stock | Bounded 909 move |
| --- | ---: | ---: |
| Peak | 12.112 ms | 11.513 ms |
| Independent missed refills out of 496 | 9 | 0 |
| Firmware XRUNs | 5 | 0 |
| Guard activations | 1 | 1 |

This is an emulator result for one specific factory pairing (not a six-plus-six load, all bank, hardware, or a release pass). The intervention intentionally knows the failing window. It has not been generalized as a scheduler policy, and is still 704 µs above the 10.809 ms release target with guard active.

To reproduce, apply window-909.patch after the original callback, stage, and single-909 intervention patches, build the strict runner, then use launch-window.sh from the lab root with FM1_DNBOX_ARP_ONSET_STAGE=1, FM1_DNBOX_909_ONSET_SWAP=6 and FM1_DNBOX_909_ONSET_WINDOW=1 for observed 2. Run verify-909-window.py. Strict 10/10 DMA unit tests; exact runner SHA-256 f352d02db919af8d08d041afb226e542c1e43e5adb6aa92522c42e8d8ea153da, receipt b91a6f86ef48fee39cd4ace5d2ea34932ea33331e4256fb930c865deeb79aab6. Next characterize what the existing cost predictor expects just before the slower dispatch and test a scene-independent, deadline-aware policy with both lane orders and unlike heavy pairs.
