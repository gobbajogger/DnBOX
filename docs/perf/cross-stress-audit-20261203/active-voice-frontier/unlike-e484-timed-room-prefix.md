# Timed native post-delay prefixes before C0 waits, hard #656+#627

After-store observer compiled from isolated copy, patch SHA-256 `d5186f1c496608cf9a4a5ab206a18b06b58f688662745787d61ef7ad001d9a60`, observer binary `7a520a7bfdca4ecc52da7931809f85f3ec44786d5954381c7ffc43a13838adf0`, verifier `4d0e72e6d6908dc44e8bd8033f2d392d131cba8c4e1c7001e43e6e5998b7f762`. Flags-off produced zero extra rows, flags-on produced all 1,024 validated word stores and one complete footer. Both executions reproduced pinned PCM, RAM, DMA and virtual NOR hashes; 352/669 failed independent DMA checks remain on unmodified Pro firmware. No hardware or installer action.

Physical e484 / guest half400, three native C1 Bass B whole deferred Room jobs:
- 1763, **18 of 20** stereo source frames definitely written before C0's wait, final dry store 8.37–12.46 µs after wait entry.
- 1764, **210 of 236**, final store 355.91–360.02 µs after wait.
- 1766, **229 of 256**, final store 379.45–383.57 µs after wait.

This is a real source-ready window for the fixed deferred route, not an observation-log-order inference. It verifies producer stores in the emulator, not shared-memory visibility, mailbox transfer, or audio savings. The sum of the upper dry tails is about **756 µs** in this replay: even ideal overlap of those original elapsed tails, at unchanged cost and no handoff overhead, cannot close the whole roughly **2.98 ms** measured gap at e484 against the 10.809 ms bar. It is a reason to prototype a bounded single-owner exact handoff, not a guarantee. Other presets/branches still need their own probes. Keep firmware unchanged pending an actual bit-exact speedup and release qualification.
