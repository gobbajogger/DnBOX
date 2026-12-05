# Two oscillator leaves and the cost of the same musical buffer

## Combined Pro replay on #317 and #649

The six replay arms use the same fixture per order, strict emulator, vendor build inputs, and legacy controller as the [isolated K2](K2-ANALYTICAL-NEAREST.md) and [cold K0 combination](K2-COLD-COMBINATION.md) checks. This pair puts the preset with a measured K2-path gain (#317) beside the preset with a measured cold K0-path gain (#649).

| Pro order | First full-wet callback, stock / K2 / combined | Peak, stock / K2 / combined | Independent misses |
|---|---:|---:|---:|
| #317/#649 | 13.763 / 13.752 / 13.601 ms | 13.763 / 13.788 / 13.601 ms | 309 / 309 / 309 |
| #649/#317 | 12.678 / 12.616 / 12.458 ms | 13.041 / 13.065 / 12.877 ms | 309 / 309 / 309 |

All six 8.5-second guest captures reached matching full wet, six voices per lane, at musical frame 185344 before guard applied. Within each order all 671 PCM halves and all physical failure IDs matched across the three arms, with first failure at flip 363 and 155 firmware-late reports. Guard later ran in every arm. The peak reductions with both changes are 162 and 164 µs versus stock. None recovered a refill or met the 10.809 ms target. The independent DMA scorers were rerun for all six arms. [Paired evidence](bank-k2-dual-leaves-comparison.jsonl), SHA-256 `16e97c6aae9f782256229ae212765d26263ab321d59c9f91bb8a4667ff4b7c0a`.

## Why selected physical misses appeared at new flip IDs

Separate from the combination test, the #891/#317 forward stock-to-K2 comparison had 29 common newly missed physical IDs and 117 common recoveries across Pro and Elite. The earliest two newly missed flips and the longest shared stretch are physical coordinates, not matched audio work. Each model was independently rescored, then the matching callback was located by its scheduled flip and matched to stock by musical frame. For all selected rows the reported lane state matched at callback start/end and both had already applied guard.

- Flips 373–374: the candidate frame 189440 spans these flips on both models, while stock runs that same frame at 375–376. The physical buffer coverage really did change from 4096 bytes to 2048 and then zero at 373–374. But rendering that musical frame got faster: Pro 12.281 → 12.047 ms, Elite 12.276 → 12.063 ms. It still overruns on both.
- Flips 565–578: the K2 arm's associated callbacks reach their finish deadlines 48 physical edges earlier on Pro and 49 earlier on Elite than the same musical frames in stock. K2 render time is 208–274 µs lower on Pro and 213–290 µs lower on Elite across these rows. The physical misses still count. The evidence does not identify why these callbacks remain over budget, cover the other new edges, or show identical full internal DSP state.

[Matched-frame evidence](k2-shared-new-miss-frame-join.jsonl), SHA-256 `d858012ecfb30a43487968f87aeaa9466552d777b300321e92e5b0ca55c73555`. No default or hardware change.
