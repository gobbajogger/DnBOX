# Pro held stress: fused zero-shaper tom loop

On exact held #867/#900, one minute with 12 verified voices, wet effects, both kits and BREAKs, baseline→candidate:

| Metric | Baseline | Candidate |
|---|---:|---:|
| Peak render | 12.817 ms | 12.786 ms |
| Independent missed refills | 3,990 / 5,170 | 3,874 / 5,170 |
| Firmware XRUNs | 2,008 | 1,956 |
| Guard events | 1 | 1 |
| Four 15 s windows | 1,041 / 1,046 / 946 / 957 | 994 / 1,009 / 939 / 932 |

Independent rescoring reproduced the 116 fewer active misses and gains in all four windows, with zero emulator flash writes. This is not a pass, and the 31 µs peak improvement leaves a 1.977 ms release gap. The added code leaves 248 B app flash and unchanged 688 B above pool reserve. Frozen object hashes differ only for drum808; address placement and musical progression can still change after relink. No physical target or end-to-end PCM parity claim.

The pre-existing closed-gate/exact +0 pulse predicate remains unchanged. This experiment runs the same skin, pitch, resonator and decay operations in a span loop rather than calling generic per-sample dispatch; it does not skip live skin noise or tail state. Pre-change callback-337 PC evidence showed 1,012 generic tom ticks, 192 on the nonzero-shaper side. Host comparison on the exact native source: 4,608 cases and 589,353 frames, including 1,675 starting with live skin, identical sample words and tom state; does not prove asynchronous native recovery.

Report SHA-256 `7b34e2dee5f7d7a73a245b00bfdb047dbece586c591ee50e8896ceefa6dbe6e9`. DMA `567b3914c1d0d484fdc6e7e51fad5fb7c3013a25a8a321029834708c380c0acc`. RAM `37c9b11ed01f6550d48ddc1846423754373e82e9a84fbb9f633567288898db4d`. ELF `43154e6f42a93b9a2cab38d28b182381d61cc5f37015e03fb3852b914a1aa3c0`. Package `444481e3593a349d5f8385f08e26a23c289d10a724d8bd515f2a6d34d16c7879`. Held NOR `a35037774cbaa0598d67fe82035fe81134b67d1238ded3afebe4b5697ede67db`. Native diagnostic patch SHA `e342e98bddc15228b8401df2004e39e6a0ed5ec3dceaa1db7e9f59c304f0870f`.

Next: one-minute authored #35/#38 cross-check is running without combining the earlier scheduling change. Qualify or rule out different routes and attribute new as well as recovered misses before considering adoption.
