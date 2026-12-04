# Live Pro refill replay checkpoint

The [fresh scored receipt](live-replay-receipt.json) contains all four independently verified strict arms on the recovered diagnostic image. Across all four, only 2,048–2,192 bytes of the 4,096-byte bank were ready at edge 218 and retirement confirmed a write into that active bank. In forward order the V3 pilot reduced peak time 13.352→13.287 ms but missed the same 350 refills. In reverse it reduced peak 13.503→13.344 ms but missed 348→350 (physical IDs 442 and 465 added, none recovered). Guard stayed active. This is stock-controller emulator fallback, not radio-active or hardware qualification.

## Trace choice

A PC-sampling replay with `FM1_TPROF` kept PCM and virtual NOR identical but changed terminal RAM and the route trace, so it is **not a valid exact timeline** for the scored failure. Its sample counts are not used to choose a rewrite.

The [passive observer port](passive-current.patch) builds on the [recreated public emulator](REPLAY-RECOVERY.md), without single-stepping or editing guard, timing charges or CPU ownership. It only logs selected PC/store markers and accumulated peer/flash service counters. `DNBOX_TIMING_MAP` accepts raw model ticks, avoiding any 8-versus-16-scale ms conversion inside the probe. Use [the map](passive-recovered-e218.map) only with the confirmed Pro ELF `d3ff581d9b2c02169e7f4752910e6b7430e08d827d9b23c6504f652bd05e2f71` and its verified XIP fallback; regenerate for other binaries. Compare all DMA event rows, PCM, terminal RAM, route trace, input and virtual NOR before interpreting it. The port compiles and its first observer-on replay is in progress. No root-cause claim yet.
