# Predictive joint workload implementation checkpoint

Diagnostic source and host decision tests only. No route or DSP behavior is changed in this firmware patch. The C decision prototype is not yet a calibrated firmware policy. It compares eligible DSP-path/core-route combinations and the fixed-DSP, bit-only 909 pilot. It is not a release claim.

Pinned stock source: 313404e9a8bc0fc3f62d8a0bd7da49c1cf2807d2. Existing vendor toolchain and controller; no hardware writes. Core plan hooks are compiled only with DNBOX_DIAG_PREDICTIVE_SNAPSHOT. The workload probe begins at the original 512-frame refill clock and captures current stock ownership, accepted sounding/release/pedal/ARP workload and DMA span before mailbox publication. Modeled variant bounds and service context are not yet wired to these live observations.

## Red/green native startup

- Fresh observer-off boot: 21 edges, 20 completed callbacks.
- First observer-on image: one priming edge; then disarm and zero completed callbacks. The retained RAM crash record gives vec1, DBG 0x1000, PC 0x01c62fc2, RETS 0x01c20334. Removing lease displacement 0xffc07e80 maps to c1_allowed+2 and the following instruction in plan_pick. Adding the probe gave LTO a second c1_allowed caller. It was outlined into XIP while a relative call remained in copied planner code.
- Corrective diagnostic-only fixed-address call: native disassembly confirms an absolute c1_allowed address and indirect call. The same Pro 950 ms test returned 21 continuous edges and generation 42, without a crash. Shadow patch SHA-256 9b3cefe9a0283f7f6f2ff6b13f9ec4654b5bf96d1312f20899d292105941e3e8. Repaired ELF 565219ad6a1223f6e910284f4c6c385f454be4a988941eafda91f5436db0e4e7, FWSC cb8d4a69e3d1a444e9a7195ccf043fc96c0161f3bf7ef0b4b752873a91fbb34f, 1,496 B XIP spare. Never copy old probe PCs or audio buffer addresses between builds.

## First full-work observation

On Pro #715/#859, strict 5.5 s replay with independent DMA: terminal record generation 856 (second 256-frame span), route 6, all five jobs active, worker not busy, six held roots per S1 part; no flash writes, 51/411 independently failed refills and guard active. This shows live snapshot publication while playing six voices per lane. It does **not** show observer-off A/A equality, heavy equivalence across boards, recovered refills, or production-ready control. The next step is same-image observer A/A and accepted-event/cost provenance before enabling any bounded experimental route.

## Host tests

From this directory compile and run:
\`cc -O2 -Wall -Wextra -Werror -fsanitize=undefined joint/test.c -o /tmp/joint-workload-test && /tmp/joint-workload-test\`.

The test witnessed red before implementation and now passes joint/DSP-only/route-only, first-generation, fallback validity and 909-only isolation cases. The timings are synthetic and not a native prediction certificate.
