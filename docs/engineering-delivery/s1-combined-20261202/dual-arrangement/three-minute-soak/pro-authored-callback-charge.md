# Pro authored #35/#38: matched callback cost

This read-only emulator measurement follows the [steady-playback edge comparison](pro-authored-retrigger-and-handoff.md). Using the same original tape and firmware, the new observer recovered both callback intervals and independently matched full DMA and USB dispatch prefixes through edges 535 and 536. The clean half completed in 10.946 ms; the failing half in 12.019 ms. These are whole callback wall times. The numbers below are modeled native instruction charges, divided by 2,880 ticks/µs, **not** per-stage elapsed times, stall time, or recoverable latency. The two cores overlap; do not sum their charges as a wall-time improvement estimate.

| Core and executed routine(s) | Half 501, µs | Half 502, µs | Change, µs |
|---|---:|---:|---:|
| C0 wait for worker (`plat_cpu2_wait`) | 1375.24 | 1987.30 | +612.06 |
| C0 generic voice loop | 3400.52 | 3390.25 | −10.27 |
| C0 outlined envelope path | 611.56 | 685.21 | +73.65 |
| C1 BLE controller address range | 248.95 | 474.34 | +225.38 |
| C1 named tom routines (808 and 909, excluding parent render calls) | 250.91 | 638.43 | +387.52 |
| C1 of which `tom_tick_mode` | 228.54 | 386.93 | +158.39 |
| C1 named hat-split routines | 0.00 | 124.45 | +124.45 |
| C1 outlined envelope path | 0.00 | 77.29 | +77.29 |

Top change on C0 is waiting, not the generic voice loop. The late worker runs additional drum paths and BLE-address instructions, along with the envelope slow path. This narrows the next probe from “the whole 808 stage” to actual 808/909 work, contention time, and Bass B readiness. The named tom/hat charges depend on admitted work and scheduling; they do not prove BLE caused the miss or that any one routine would recover the whole difference. Do not remove protocol behavior, sound, or the guard to recover headroom.

**Next cross-case comparison:** the already host-verified 909 coordinate optimization previously recovered 122 refills on unlike #867/#900. A same-tape, one-minute #35/#38 Pro candidate replay is running; the original benchmark, load checks and physical refill scoring remain unchanged. After it, selected-PC branch census will confirm whether the authored envelope routine spends substantial time on stable lifecycle work or obligatory edges. Do not infer the result from either the previous workload or the aggregate profile.

- Charged observer SHA-256: `aa70b57fe76fd9f2a854ae6e0b3dd775f1df254ad5570987a5bc615c7a0b4588`
- Clean/late charged report digests: `4ffd076500066f324b475a85dbaf26e4aaf3aa7949272d529d04c5cc22fb4eae` / `42c3b2cc55d30bf8335b6f4ee7d9f10804f445e4eefe4f7865d83773aaac23cf`
- Candidate ELF: `d59b28febd546c132d91c7004d380749b5f58658cf68a6fc8f88d4fe4e398eba`
- Candidate package: `618b6a4de064cdf68dd392c02c841ed251a505ee01549dab13be0870e635cb22`
- Candidate virtual NOR (only the authored pattern sector transplanted to the prior candidate image): `333ef7403e30d6f7577a06ae8edcd4b7e5076f018a8ad169f7590149c183d115`

The observer's exit-only attempt to persist anonymous virtual NOR produced `No such file or directory`. The gating evidence requires zero emulated flash writes, unchanged virtual NOR bytes, a successful emulator exit, and exact trace prefixes. No hardware writes or production changes.
