# Pro 396 MHz: isolate the Bass A/B timing difference

**Status:** Strict emulator diagnostic, not native hardware qualification or a firmware policy change. The stock Pro image, factory pack, controller, audio cadence and audio deadline are unchanged. The emulated CPU rate is 396 MHz; the independent ALNK witness continues to require a 512-frame half every 11.605333 ms. The release target remains 10.809 ms with no guard, missed refill or dropout.

## Same workload, two placements

The accepted lane signatures match after swapping preset positions. At logical callback 369 (ends at frame 188928), both orders ran #859 on core 0 and #715 on core 1 in both 256-frame stretches. Both ran the first stretch with the 909 on core 0. For the second stretch (starts at frame 188672), the reverse order switched the 909 to core 1 and the forward order did not. The 808 stayed on core 1 and commit/mix order did not change. The #859 render itself was approximately 4.27 ms in both orders.

| Bass A / Bass B | Stock route, second stretch | Stock time and DMA edge 375 | Reciprocal move, time and edge 375 |
| --- | --- | --- | --- |
| #715 / #859 | 6: 909 on core 0 | 11.663 ms; missed, 2,048 / 4,096 B | 6 → 7: 11.026 ms; made, 4,096 / 4,096 B |
| #859 / #715 | 11: 909 on core 1 | 10.970 ms; made, 4,096 / 4,096 B | 11 → 10: 11.671 ms; missed, 2,048 / 4,096 B |

The change is one 909 routing bit for one stretch in the emulator. Both trials had exact prior callback markers, prior DMA records, and 765,952 PCM bytes before the intervention; the target's observed lane signatures also matched at its start and end. The move changes when core 0 starts the heavier preset by 0.886 ms in opposite directions, not how long that preset takes to render. Guard was applied at this callback in all arms.

In the forward run the move recovered physical flips 375–377, and introduced a failure at flip 379 in the common window. That later edge is not a new DSP workload: the same logical callback ending at frame 190464 remained slow (12.164 → 12.113 ms) and was now due two flips earlier. The complete buffer seen at stock flip 379 instead appeared at alternate flip 377 with the same fingerprint. Independent event and logical-frame checks are both necessary. In the reciprocal run removing the faster route added failures at 375–376.

## Why the current chooser diverges

For the second stretch the stock cost model estimated route 6 at 130,512 ticks and route 7 at 133,200 in the forward order, so it stayed on 6. In reverse it estimated route 10 at 133,038 ticks and route 11 at 124,132, crossing its 1/16 switch threshold. Replacing the order-dependent overlap estimate with calibrated stage timing is a candidate for testing, not permission to force both kits onto the same core everywhere.

The earlier fully loaded callback is still late before guard in both orientations (11.974 and 11.978 ms). This experiment is neither a release pass nor a preset-pair coverage result for a new build.

## First fully loaded refill, before guard

A separate same-start probe moves only the 909 in both 256-frame stretches of the first fully loaded callback (ends at frame 186368). Exact prior DMA records, callback markers and 745,472 PCM bytes match the control in each order. Guard is not yet applied in any of these four target callbacks. The observed end-of-refill lane signatures match their controls.

| Bass A / Bass B | Stock callback | 909 on worker | Independent flip 365 |
| --- | --- | --- | --- |
| #715 / #859 | 11.974 ms | 11.050 ms | missed → made; 2,048 → 4,096 B |
| #859 / #715 | 11.978 ms | 11.048 ms | missed → made; 2,048 → 4,096 B |

The two routed timings differ by 2 µs and both still exceed the 10.809 ms target by about 0.24 ms. In the short common trace window, the forward diagnostic recovered physical flips 365, 376 and 377 and added failure 379. The reverse recovered 365 and 374 with no added failure. These are transient interventions and not full-playback qualification; no firmware default or device clock was changed.

## K2 plus 909: first forward refill under 10.809 ms

On Pro at 396 MHz, with #715 in Bass A and #859 in Bass B, the first fully loaded callback at logical frame 186368 measured 11.974 ms on stock, 11.050 ms with the 909 move alone, 11.729 ms with K2 alone, and **10.804 ms with K2 and the 909 move together**. The combined run is an actual separate replay, not an extrapolation. Versus the same K2 firmware without the intervention, prior callback markers, prior DMA records, 745,472 PCM bytes, the start and observed end-of-refill lane signatures matched. Guard was not applied; independent flip 365 gained all 4,096 bytes before the deadline instead of 2,048.

This is a 5 µs margin on one callback in one order of a 5.2-second scoped emulator replay. Later misses remain: in the short common window, flips 365, 366, 377 and 387 recovered, while 373 and 385 failed newly as physical flips. The reverse-order comparison and a wider legal adaptive policy are not qualified. The physical clock and firmware defaults are unchanged.
