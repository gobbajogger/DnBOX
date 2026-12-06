# Why the two lane orders diverge at edge 340

Same exact factory #002/#900 Elite capture and callback 339. The passive mailbox observer rebuild reproduced all 130 captured mailbox rows across two runs, and the receipt matched the independent earlier run byte for byte. Tape, PCM, strict DMA and terminal RAM were individually checked against the corresponding uninstrumented hashes; both NOR files verified unchanged. The published callback boundaries and measured lateness are unchanged. No firmware changes.

Both orders render the older 12-frame segment, the 244-frame segment following the ARP note onset, then another 256 frames. The heavy #900 lane stays on core 0 in both orders. In the first two segments core 1 runs 808 and the lighter #002 lane in each order. **Only for the final 256 frames**, the faster order also dispatches 909 to core 1. With #900 in Bass B, core 0 keeps both #900 and 909. The 909 completion records independently confirm the dispatch, not just the mask write.

| Checkpoint elapsed from callback start | #900 in Bass B (late) | #900 in Bass A | Gap |
| --- | ---: | ---: | ---: |
| Last 256-frame segment starts | 6,381.195 µs | 6,317.370 µs | 63.825 µs |
| Last segment finishes ordered bass mixing | 11,506.188 µs | 10,859.206 µs | 646.982 µs |
| Callback finishes | 12,112 µs measured | 11,444 µs measured | 668 µs |

The growth in the gap through that last segment is **583.157 µs**. The later stages add only about 21 µs to the placement gap. Stage records are globally timestamped; core 1 slice ticks are not global wall time or additive service times. The result identifies a strong scheduling hypothesis, not a controlled causal speedup: reproduce it by moving just 909 off core 0 for that same segment in the Bass B arrangement, and test the converse in Bass A. Preserve drum work, S1 note work, guard thresholds, and ordering. Neither stock order is a release pass.

Reproduction: apply the additive stage observer after the original callback observer, set FM1_DNBOX_ARP_ONSET_STAGE=1 and replay both existing observed arms. Run verify-stages.py, then compare-stages.py from the lab root. Exact emulator runner SHA-256 4c9c78e34fa5973263d7bbf6cb2fb7716d19d356ba2f501a7b7a8a5b07a908a7; 10/10 strict DMA tests; raw stage receipt SHA-256 2c33e5c82c7763d90c2ddf290bf95e760804f413b67ad52eb983208a0d1974ab.
