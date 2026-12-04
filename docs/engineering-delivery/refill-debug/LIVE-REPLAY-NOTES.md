# Live Pro refill replay checkpoint

The [fresh scored receipt](live-replay-receipt.json) contains all four independently verified strict arms on the recovered diagnostic image. Across all four, only 2,048–2,192 bytes of the 4,096-byte bank were ready at edge 218 and retirement confirmed a write into that active bank. In forward order the V3 pilot reduced peak time 13.352→13.287 ms but missed the same 350 refills. In reverse it reduced peak 13.503→13.344 ms but missed 348→350 (physical IDs 442 and 465 added, none recovered). Guard stayed active. This is stock-controller emulator fallback, not radio-active or hardware qualification.

## Trace choice

A PC-sampling replay with `FM1_TPROF` kept PCM and virtual NOR identical but changed terminal RAM and the route trace, so it is **not a valid exact timeline** for the scored failure. Its sample counts are not used to choose a rewrite.

The [passive observer port](passive-current.patch) builds on the [recreated public emulator](REPLAY-RECOVERY.md), without single-stepping or editing guard, timing charges or CPU ownership. It only logs selected PC/store markers and accumulated peer/flash service counters. `DNBOX_TIMING_MAP` accepts raw model ticks, avoiding any 8-versus-16-scale ms conversion inside the probe. Use [the map](passive-recovered-e218.map) only with the confirmed Pro ELF `d3ff581d9b2c02169e7f4752910e6b7430e08d827d9b23c6504f652bd05e2f71` and its verified XIP fallback; regenerate for other binaries. Compare all DMA event rows, PCM, terminal RAM, route trace, input and virtual NOR before interpreting it. The first passive replay reproduced all six artifacts exactly; see the measured timeline below.


## First invariant timing readout: forward Pro, selector 24, e218

The [passive receipt](passive-e218-receipt.json) reproduces the unobserved DMA, PCM, terminal RAM, route trace, exact staged package and virtual NOR byte-for-byte. In the final 256-frame span, stage 0 to stage 4 took **5.136 ms**. Core 1 accumulated **4.955 ms of modeled service** in that interval, of which **0.140 ms** was core-1 flash stalls. 256 generic voice entries were seen on that core. This is not 4.955 ms exclusively inside the voice routine, and it does not measure core-0 wait time.

Final mix left only **437 µs** before the playback bank switched. The FX path still entered another three chunks **40, 82, and 124 µs after the flip**; the last observed master entry was **151 µs late** relative to the flip. DMA independently proves the bank was only half-filled at activation and then modified while active. This establishes the failing critical path for this window: substantial peer work before mix completion, with the unchanged tail still running when DMA switched. It does not yet separate every job within core 1 or show that altering the tail alone would qualify both orders. Next compare the same logical span under normal routing and the reverse order, then choose the measured service bucket to shorten.


## Cross-check: reverse-order pilot and forward normal planner

The [three-arm passive comparison](passive-e218-comparison.json) passed all six observer equivalence checks in each arm.

| Arm | Final span stage 0→4 | Core-1 service (incl. flash) | Core-1 flash | Headroom at final mix | Last master entry vs flip |
| --- | ---: | ---: | ---: | ---: | ---: |
| #867/#900 normal | 5.076 ms | 5.058 ms | 0.158 ms | 0.602 ms | −49 µs |
| #867/#900 pilot | 5.136 ms | 4.955 ms | 0.140 ms | 0.437 ms | +151 µs |
| #900/#867 pilot | 5.100 ms | 4.997 ms | 0.129 ms | 0.504 ms | +86 µs |

The busy peer and late tail repeat in reverse. In forward, V3 does about **103 µs less** peer service during this span, but its span begins **104 µs later** and its final mix leaves **165 µs less** margin. Those are concurrent observations, not independent savings to add. It is possible to reduce work or peak yet delay the critical handoff. Neither Flash relocation by itself nor a lower aggregate peak explains away the measured misses. The next small causal test should label exact exclusive job/wait intervals in the final span and hold timing/inputs fixed, rather than extrapolate from generic-call counts.


## Exact named call spans: forward #867/#900

The [second passive port](passive-span.patch) layers over the first observer and closes selected call spans only when the actual return PC and original stack pointer match on the same core. It does not change emulated time or run-loop granularity. With [this map](span-recovered-e218.map), the two instrumented replays again reproduced all six strict artifacts byte-for-byte. All 256 observed generic voice entries in the final span paired exactly.

| Arm | Inclusive core-1 generic-voice service | Other core-1 service not yet attributed | Named core-0 wait elapsed before flip |
| --- | ---: | ---: | ---: |
| Normal 20 | 1.870 ms | 3.189 ms | 1.749 + 0.082 µs |
| Pilot 24 | 1.869 ms | 3.086 ms | 1.749 µs |

[Call receipt and hashes](span-e218-forward-receipt.json). The measured direct wait function was not the several-millisecond cost. This doesn't rule out dependent work or waits in other routines. Generic voice service is nearly unchanged between these arms, and only accounts for about 1.87 ms of the nearly 5 ms peer service in this span. Attribute the other ~3.1 ms by instrumenting mutually exclusive 808 and Synth One job branches and their effect/output work before prioritizing an optimizer. In the absence of an additional timeline, do not claim that all remaining time was synth code, or infer that eliminating the named wait would repair scheduling.
