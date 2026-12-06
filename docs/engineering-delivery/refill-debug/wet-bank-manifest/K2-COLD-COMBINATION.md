# K2 plus the isolated cold K0 helper: matched Pro result

This comparison adds [the isolated both-quiet K0 leaf](COLD-BOTH-QUIET.md) to [the K2 analytical edge check](K2-ANALYTICAL-NEAREST.md). It does not include the archived broadly fused K0 implementation. Both arms were built from source `313404e9a8bc0fc3f62d8a0bd7da49c1cf2807d2`, with the same toolchain, controller, preset pack and rebuilt strict emulator. The additional source change is confined to the cold leaf. The combined Pro image used 550,632 app bytes, 64 more than K2-only. The two host PCM/state digest modes each matched across 906 catalog presets plus 13 directed live edits.

| Pro order | First matched full-wet buffer | Peak | Independently missed halves | Firmware late | Guard |
|---|---:|---:|---:|---:|---:|
| #303/#649 | 13.793 → 13.621 ms | 13.793 → 13.621 ms | 310 → 310 | 155 → 155 | 1 → 1 |
| #649/#303 | 12.615 → 12.447 ms | 13.064 → 12.880 ms | 310 → 310 | 155 → 155 | 1 → 1 |

Each 8.5-second guest capture reached a verified full-wet six-plus-six frame at musical frame 184832 before guard applied. For each order, the 671 captured PCM halves and every failed physical refill ID were identical, with first miss 362. The combined image removes 172/184 μs from the peak on this saturated pair, but recovers no refills. Neither order meets the 10.809 ms target. This proves the local timing improvement survives stacking, not that the changes are additive in all workloads. Keep both experimental until other same-build workloads and independent deadline gates are verified.

- K2-only Pro sealed package: `e144d9e7ca5c0219961b855368000279f38f02fad3c78cc42b08dc40666b8371`.
- K2 plus cold K0 sealed package: `1aeb431b67105f114ddcd1ca0ba3e5ad54eb6d4e3b73c62fdc0c149378229f04`.
- Rebuilt strict runner: `673ae8f6264f9d69b9b60994ed51a9a55cb48640b722b1e0e01798d9ce079f7e`.
- [Paired receipt](bank-k2-cold-comparison.jsonl): `9f35891ff90988d0456e55551a76136976de43b2212aa63e3f146523bf343b91`.
