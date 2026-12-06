# Matched Pro wet six-plus-six instruction charges

On the pinned vendor Pro firmware 313404e, callback 400 ending at musical frame 204,800 has six active Synth One notes per lane, both inserts measured active, and matched sampled S1 state after swapping presets #867 and #900. Original peak at this callback 12.461 / 12.788 ms. The guest outputs (PCM, DMA, terminal RAM, NOR, input tape and firmware package) matched the corresponding uninstrumented runs independently. Ten strict DMA unit tests passed. This is **instruction charge**, not wall time, cache time or a sum across overlapping cores.

The exact stock Pro ELF SHA-256 `2f2783bfefcd60ca7f96fa760d2ca8bdd564785bfe04903f9e399c49b23ebe69` and package `9ef4baa18538eaf496dc64e21c7263c4fd6a2130df2b87890dc02a0e0b99e956` were independently rebuilt. Linker `_s1_hot_start=0x01c08000`, `_s1_hot_load=0x02000180`, `_s1_hot_limit=0x01c144d8`; stock code uses the verified RAM offset at this image. The resolved generic voice function is linked 0x02006d80–0x02007d77, copied to 0x01c0ec00–0x01c0fbf7. The compact receipt contains top 35 256-byte pages on each core; count only pages wholly within the function for a lower bound, omitting its partial last page and any pages outside the ranking.

| Bass order | Core 0 generic voice, at least | Core 1 generic voice, at least |
| --- | ---: | ---: |
| #867 / #900 | 2.897 ms | 2.649 ms |
| #900 / #867 | 2.649 ms | 2.897 ms |

The cost follows the patch that swapped cores. Two neighboring SRAM pages (0x01c0f900, 0x01c0fa00) already account for 1.238–1.344 ms on a core. They straddle sub/FM/noise and filter code; a 256-byte bucket is not enough to credit a whole page to a single operation. A conspicuous XIP page 0x02009700 accounts for 0.604/1.040 ms on core 0 and spans worker wait/start plus adjacent routines; do not count it as an available DSP saving. None of this means running the generic voice code in flash: the observed hot PCs are in SRAM.

Receipt SHA-256 `2bfb3efa39e5de51f09831edd32ecb9bf5c83ffb1f1d508e1ee7d6b2604fb246`. Next use full instruction-PC attribution, separate wait from DSP and identify the best shared, audio-preserving reduction. No firmware changes, no release pass.

To repeat, start with the Pro stock replay pins and held fixtures used in [the Pro screen](PRO-HEAVY-909.md). Apply the published emulator patches in the established order: witness/public port, callback, stage, intervention, window, predictor and policy, then heavy-op-profile.patch. Use the same strict runner for the control with no charging trace, and for the observer with only FM1_DNBOX_HEAVY_OP=1. Use launch-op-heavy.sh with the exact lab layout and verify-pro-op-shares.py. No scheduler override env is set in either run.
