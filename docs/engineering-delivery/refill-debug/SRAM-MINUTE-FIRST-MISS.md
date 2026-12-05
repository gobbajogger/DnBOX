# Restored strict SRAM minute, Pro unlike #657/#900

The 60-second active scene follows the established bend, mod-wheel, sustain and retrigger tape. This is **not** the host all-controls stimulus. Exact stock-split control ELF `78d78c273765823e4708ab6aa0a609685f69da1f091dc0ecd9fb146296e5dbf8`, restored runner `14427e2f11259b670a4807efa94317395871f14e11eeeefe3e763cafe2e5ed10` (different runner build hash from the earlier archive). Existing controller, no route force or hardware writes. Recovered short #867/#900 reproduced the earlier 12.650 ms / 260 failures on this restored runner.

| Lane order | Peak | Missed independent deadlines in the active minute | Firmware XRUNs | Guard count |
| --- | ---: | ---: | ---: | ---: |
| #657 then #900 | 14.113 ms | 5,170 / 5,170 | 2,588 | 1 |
| #900 then #657 | 14.107 ms | 5,170 / 5,170 | 2,589 | 1 |

Both minute replays delivered all 256 scheduled MIDI messages, ran the actual relocated SRAM voice entry, and had one uninterrupted DMA arm with no reset or virtual NOR changes. These are DMA deadline results, not a count of audible gaps. No run met the 10.809 ms release target, and the saturated miss counts are not a sensitive tuning metric for small changes. [Scored receipt](minute-receipt-small.json)

## First failing refill from each minute

On the same package, emulator, staged NOR and input tape, a short passive replay reproduced every PCM byte in its 1,531,904-byte prefix for each order. Raw DMA rows are identical well beyond the observed first failures at edges 726 and 725 (first shifted ticks at edges 746 and 747 after the observed window, respectively). The trace ends earlier than the full capture, so it does not assert equal end-of-minute RAM.

| Order | Core 0 synth end vs bank flip | Core 1 synth end vs bank flip | Valid bytes at activation |
| --- | ---: | ---: | ---: |
| #657 then #900 | +205.775 µs | +221.368 µs | 2,048 / 4,096 |
| #900 then #657 | −890.313 µs | +269.015 µs | 2,048 / 4,096 |

In the forward first miss both synth jobs run past the flip. In reverse one core finished early while the other did not. The late core's measured flash stall time in the selected synth call is 9.167 µs forward and 0.000 µs reversed. This fixes where to look in the interval, not a claim that all scheduler overlap has been eliminated or that a single tiny arithmetic optimization will close the complete heavy case. [Short trace receipts](first-miss-receipt.json)

Continue with same-input isolated A/Bs. Choose from the measured voice path, check PCM before the first missed refill and independently scored deadlines; if workloads are saturated, compare exact callback progress and timing as diagnostic evidence rather than comparing only total misses. The full test remains open.
