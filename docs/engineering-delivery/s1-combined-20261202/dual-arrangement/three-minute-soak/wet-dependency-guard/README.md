# Room and Phaser dependency-specific admission: authored A/B

Pro, original authored #35/#38 one-minute tape, both ARPs fired, Delay/Room, both drum kits and five BREAKs verified. This is the independent Room/Phaser guard only: no tom, envelope, or scheduling prototype combined.

| Metric | Baseline | Specific guard |
|---|---:|---:|
| Peak render | 12.525 ms | 12.043 ms |
| Independent missed refills | 1,040 / 5,170 | 257 / 5,170 |
| Firmware XRUNs | 523 | 129 |
| Guard events | 1 | 1 |
| Four 15 s windows | 272 / 276 / 256 / 236 | 56 / 73 / 64 / 64 |

75.3% fewer active missed refills and 482 µs better worst render in this workload. Still 1.234 ms above 10.809 ms, with missed refills and guard, so not ready. Terminal notes and PCM hashes differ because these real-time replays are not state-aligned. The independent re-score matched the strict raw DMA and RAM digests; zero virtual flash writes.

The slow fallback had treated any moving smoother (including pitch) as if all wet controls were changing. The guarded variant checks only the actual Room and Phaser inputs for the exact binary32 fixed point, including signed zero and relevant controls in each path. Existing delay/bitcrush guards, LFO sample order, Room admission bounds, per-sample processing and relevant-moving fallback are retained. The attached patch is unapplied.

Host reference and candidate rendered full 906 presets and 14 directed edits; matched PCM and normalized state digests. Directed checks now exercise every compact smoothing slot for nonzero movement and signed zero. Relevant controls keep their appropriate fallbacks; unrelated pitch permits admission. Stock compiler-control object equals the pinned native s1c.o byte-for-byte; only the candidate s1c.o changed in the measured firmware relink. Pro fit: 440 B app flash, 688 B above pool reserve. Native asynchronous recovery, physical performance, and the full release matrix remain unverified.

Candidate report SHA-256 `0bef152c962e1d7e70b9ae656caf9c2df2f8882c58696bfc49efe32eeb43e8aa`; DMA `32a503c5a5c2baac005a1e102474f76ccde3d5916897dd175ed332511255aa17`; RAM `63bf83f52bbf4d4eaed35f4c7e860e04495b7f9811200d601122b0f4dad38a54`; ELF `d637d50f3ac8df02788968c06128be635dc475ec8da23e1fe67d9915c807d926`; package `5f8ce3efea5574bc3431967d6e5a3e389e6d5e05d0022b07d48a61ca9b013fca`; NOR `1444b30f61b0aabcfa4c43c17b3d7b8405a14821cb6e65bb444f0eb06268a90c`; unapplied patch `c28318a3064239a35f91b695c318dd6864745d7b38347c269e23b835e7d92189`.

Next: same isolated binary on held #867/#900 under the original one-minute tape, then measure which dependency gates activate natively rather than assuming generalization. Keep trying to close the remaining gap without changing voices, latency, guard or effects.
