# Pro release-cache placement control and isolated 808 timing

Same Pro #35/#38 one-minute tape and arrangement as the [release-cache A/B](pro-authored-release-cache.md). The placement-only control moves the fallback to flash but leaves the original release arithmetic route unchanged.

| Variant | Peak | Missed refills | Four 15 s windows | XRUN | Guard |
|---|---:|---:|---|---:|---:|
| Original | 12.525 ms | 1,040/5,170 | 272 / 276 / 256 / 236 | 523 | 1 |
| Fallback placement only | 12.509 ms | 1,048/5,170 | 214 / 324 / 263 / 247 | 527 | 1 |
| Release cache + placement | 12.494 ms | 858/5,170 | 197 / 224 / 249 / 188 | 436 | 1 |

The placement-only change does not explain the reduction: it misses eight more refills than the original across the minute, while the combined image misses 190 fewer than placement-only and improves every window. These are native emulator comparisons between linked images; layout and DMA arm timing still change (the cache arms ~0.8 µs earlier than placement-only). Do not attribute every recovered refill to one instruction or claim native waveform parity. All variants still fail. The placement control kept the full load, verifiable DMA/RAM digests, zero guest NOR writes and unchanged pool reserve. The release-cache candidate is running the unchanged Pro #867/#900 tape separately to test that the result generalizes.

## Dominant 808 subspan on original firmware

Exact-prefix observer confirms both jobs use 256 frames, the same lane mask and worker plan. C1 enters the 808 stage immediately after 909, without waiting to enter it. Stage 1→2 lasts 1,240.830 µs on clean job 2279 and 1,616.051 µs on late job 2285. In that interval, modeled `tom_tick_mode` cost rises 114.35→244.66 µs and the named hat-split paths contribute ~104 µs of extra work. BD and SD remain approximately 242 µs combined; there is no evidence that simply rebalancing those alone delivers 0.3 ms. The candidate place to measure next is a contiguous BD/SD/first-tom prefix, not individual lanes selected out of mix order. The existing narrower reverse-prefix path uses a different worker mask; do not broaden it without measuring the first tom and C0 spare time and proving prefix ownership. No BLE-address work appears among the leading samples in these measured 808 intervals. Other phases are not ruled out.

- Placement ELF: `29dc2278cb896c4ec2573ccd036736d94e7560c3ade5d11832a8891fd2d36486`
- Placement report: `804779160e159f60533679542f6bde03f186a57c1253ea2d9f33155ba10d822e`
- Placement DMA: `74b515ce96af9cdf2ed9780e4733862eb37aae8ac95d47556358f6fad0cfd3fa`
- Clean/late 808 interval report SHA-256: `6bcd25dbe32665862b9b0d8b9ae981ffdc7c9b353928be1146665e17a6f1806a` / `c7da54bd390058412338a9da9226973de7a88dfda58f79f25e9360cd5a7ed8f7`
