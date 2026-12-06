# Emulator-only exact twin replay feasibility

No firmware repo edits, hardware or Git writes. The copied image is the packed-room-frame-noise Pro directpair fixture; environment modes are intentionally the exact image only.

- `bash build.sh` sources local preflight emulator code, patches the core and SoC in this directory, uses cached prior dependencies and thin LTO.
- `bash run.sh route` first runs both real synths under a forced both-kits-peer route and audits canonical before/after S1 bytes and raw separate PCM, without copying B state or PCM.
- `bash run.sh replay` is only an optimistic same-half oracle, not target timing, after a clean route audit. It transfers only changed canonical bytes plus raw PCM, using disjoint B-owned destinations; no host time is charged. The fixtures use only held twin #827. Neither nonempty paired raw A/B nor generic engine equality is assumed from a preset number alone.
- `python3 score.py route-p827-827-directpair` checks the independent DMA receipt plus overall peak, underruns and guard counters. Containment outside the diagnostic 4.45–6.2 s interval and full arrangement release gates are separate requirements.

Actual native ABI addresses for this image: dispatch result 0200d3fe/01c1527e, 808 split store 0200d41a/01c1529a, S1 part entry 0206655e, caller continuation 0206a53a. The leaf is void; the continuation sets r1=1, returning wrapper status independently. The runtime/active Room/Delay canonical readback is 9560 bytes (the 5344-byte runtime minus nine normalized pointer words, 2100-byte Room, 2152-byte delay). This initial microbench does not witness all external stores; that is a prerequisite before a positive result could nominate guest code.

## Pinned 6.25 s phase-0 result

Window 4,450–6,200 ms; complete DMA windows exclude the first transition refill. Same fwsc SHA256 `bc13943e94145870ddd65bcbee9bde432dd5d14ebed3ad3e85dfb7418d96ac9f`, native ELF `a7af6352fb77f064e83edb283b4e2efb4df67c87b59a97f49e20f867f017a01a`. Both traces have the same exact DMA cadence: arm 2,033,021,376, period 33,423,360, 477 edges including two priming, and 2,048 bytes per DAC half. No NOR writes, full unchanged flash SHA256 `f575ee6d31f69aa0a22f588257274da99977b4c689d2cd533f9af56208ff0468`.

| Mode | Whole run max / XRUN / failed DMA | Eligible window failed DMA |
|---|---:|---:|
| Both kits on peer, both real S1 renderers | 14.630 ms / 77 / 154 of 475 | 150/150 |
| Both kits on peer, zero-charge B leaf replay | 12.428 ms / 2 / 4 of 475 | 0/150 |

Control checked 194/194 leaf pairs with identical canonical prestate, canonical poststate and raw L/R. Largest state delta 1,906 changed bytes plus up to 2,048 bytes raw PCM. Replay substituted 389 leaves. A separate same-binary staged replay is byte-identical to the original replay in full DAC, DMA, RAM and NOR. It measured 150 fully in-window firmware refills at 9.307 ms max, all at or below 10.809 ms. However, guard fired at 4,431.80 ms and remained **applied throughout** the window: shortened 808 tails were already in effect, and holding unchanged guard count is not sufficient. The result is a placement lead, not full-quality parity, physical-device timing, a native performance result or release acceptance.

The native output slots are [01c75200,01c75600), [01c75600,01c75a00), [01c75a00,01c75e00), [01c75e00,01c76200), disjoint from both owned runtimes and active Room/Delay rings. No address-valued word is copied. Raw DAC traces between control and speed oracle first diverge at edge 325/4,477.64 ms, and differ on 153/477 halves; the intentionally failing real-renderer control cannot serve as whole-audio reference. Raw DAC SHA256 control `906eb7e967c162bf7d79d03dc4fea23b2ea11480840d05981247556a23649cf3`, replay `2d65ee2122ce6f8567ea84b3af408ac7875be8ace2ee4506f64ce50e40e0d074`.
