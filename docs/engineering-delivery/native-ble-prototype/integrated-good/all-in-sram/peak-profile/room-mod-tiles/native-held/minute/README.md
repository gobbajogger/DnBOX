# Retain modulated Room tiles as the Pro diagnostic incumbent

Both complete one-minute Pro strict A/B tests now pass the **comparison** for carrying the optimization forward: the same inputs within each candidate/control pair, matched independent DMA coverage, reduced peaks and fewer failed refills in each of the four bins in both lane placements. The reverse order uses the mirrored tape so each preset receives the same performance across placements. Clean native PCM parity remains [bit-identical](../clean/README.md). Neither heavy arrangement passes the release gate.

| Presets A/B | Peak control → tiles | Active failed refills / 5,170 | XRUNs | Guard |
|---|---:|---:|---:|---:|
| #867/#900 | 13.010 → 12.921 ms | 4,922 → 4,452 | 2,473 → 2,243 | 1 → 1 |
| #900/#867 | 12.707 → 12.479 ms | 4,530 → 2,794 | 2,299 → 1,447 | 1 → 1 |

Every 15-second bin gains 109–123 fewer misses forward and 399–469 fewer mirrored. Both arms are still more than 1.6 ms above 10.809 ms. Both run mask 10 in terminal readback; no scheduler edit. The +31,925 tick arm shift in each pair precludes same-edge causal counts and heavy PCM equivalence claims. Each arm checked exact final protected bytes, unchanged virtual NOR, no Delay lease, and exact terminal presets/bend/damper. Differences are aggregate verified timing and scoring on these workloads.

## Complete opt-in test recipe

Keep the prior sine-incumbent flags and all-in layers, plus [room-mod-tile.patch](../../room-mod-tile.patch) with `DNBOX_DIAG_S1_ROOM_MOD_TILES=1`; keep the measured-mix planner and the generic control-outline experiments off. Rebuild under exact normal fit/ROM, fixed flash placement, and verified permanent-code closure. The reconstructed tests used the same deferred radio object and loader on both arms, as documented in [native held](../README.md); both are radio inactive, no supported hardware/default change. Candidate ELF `6f873f11c1784ba4fb0e19c8c6b31c5c4f0c372f0b8fb83375f55f8551e3d01b`, package `65044e1140da24900758368009104caa2e719fb2e6f537e7850d8c07fa2210bf`. No package or raw PCM distributed. Keep this as the next Pro emulator comparison baseline, expand to other unlike high-cost presets, transitions and authored ARP, and require Elite and services coverage before making any wider claim. No added latency or changed voice/effect/guard limits.

[Full paired receipt](room-full-receipt.json) · [independent comparison script](compare-room-minute.py)
