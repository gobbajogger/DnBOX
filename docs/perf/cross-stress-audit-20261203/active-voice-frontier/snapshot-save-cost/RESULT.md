# Modeled native snapshot-only cost on Pro, same-image validated

Passive marker off/on scores and full PCM, DMA, terminal RAM, staged NOR hashes match on the exact save-only candidate; off score also matches the prior uninstrumented snapshot run. The observer completes **6/6** qualified C1 saves with no rejected, invalid, clipped, or unpaired marker. Window matches guest callbacks 424/425 of the relocated Pro #656+#627 severe scene. Probe uses the isolated size-optimized cold-XIP journal copy implementation with dead-A planes. No C0 ownership handoff yet.

From C1 helper entry through the original caller resume, per-span modeled elapsed intervals:
- callback 424, n80/176/256: **12.51–20.70**, **16.12–24.35**, **19.99–28.21 µs**. Sum upper **73.26 µs**.
- callback 425, n256/194/62: **22.53–30.88**, **17.80–26.00**, **9.97–18.20 µs**. Sum upper **75.08 µs**.

This bounds only the six sampled cold save invocations, not hardware wall time or all future states. It neither proves safe visibility/recovery nor estimates worker publication/Room transfer or total performance. The save-only severe result remains **326/669 failed refill checks, 164 XRUN, guard once** with peak 13.963 ms. Don't attribute the earlier varying peak or failures to measured helper cost alone. There is no release or default change; a larger end-to-end pipeline/compute improvement is still required.

Observer binary SHA `374e3b04e7b57b118cfb09c19f48563548a5c11091ee6e87c6ad3d5e0bca78cf`, source patch `f264a08da3d3d58380d7b895fa43a0f51b118dc4231dc955560148cc20819b03`, identical score SHA `738be0dd94fd0d90646b55aa41bfba346c806ee6957ef2ce5e7d1b8eedd23dc3`.