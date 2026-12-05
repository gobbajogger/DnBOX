# Cross-check the tighter attack proof with authored ARP

Native direct-refill, 360 MHz, 8.5 seconds, phase zero, both boards.
No change to the real authored ARP/SEQ route. The load snapshots
verify both lanes fired, each receives six held inputs, both factory
Delay and Room are on and both kits trigger 11/11. The simultaneous
voice count varies by ARP; these are not the direct 12-held-note rows.

| Authored pair | Elite | Pro | Result |
| --- | ---: | ---: | --- |
| #35 + #38 | 11.990 ms | 11.988 ms | 6 firmware XRUNs, 12/669 bad edges each |
| #900 + #900 | 14.249 ms | 14.226 ms | 166 firmware XRUNs, 332/668 bad edges each |

The earlier #35 + #38 onsetsplit run had 9/10 XRUNs and 18/20 bad
edges. The new candidate reduces those misses, but both routes
still fail the guard and deadline. #900 + #900 stays far from the
release target; the tighter attack proof is not a full ARP fix.

## #657 short native check with exact square-sub phase sign

Usual single #657 + Chicago fixture, not authored ARP. Apply only the
[existing square-sub patch](../voice-square-sub.patch) and
`-DDNBOX_DIAG_S1_SQUARE_SUB_SIGN=1` to the tighter [local attack
candidate](../exact-room-and-attack/). Same math for the sub mix;
the phase predicate replaces the sine sign lookup. All 906 host
renders and 11 directed program runs matched.

Elite/Pro peak 10.974/10.983 → **10.915/10.923 ms**. Guard still
activates once; zero firmware XRUNs and zero independently failed
refills of 671 on each run. The guarded native DAC is not identical
to the previous phase-zero capture; do not use the guarded capture
as a sound-parity verdict. XIP free remains 572/580 bytes. No repair
to the release gate, default or Nightly deployment.

The passive Pro reruns have identical PCM and DMA witness to their
own unobserved runs. The tighter-attack-only image first trips the
guard at 4.649933 s, 10.834 ms (93% instantaneous, 77.289% rolling).
The square-sub combination first trips it at 4.939628 s, 10.391 ms
(89% instantaneous, **85.027% rolling**). The first trip moves later
and switches to sustained load, so only shaving the single largest
callback is not enough. The peak shape also changes: 48+208+256
at edge 621 vs 216+40+256 at edge 600. Treat raw guarded capture
differences as unresolved by audio matching; deliberate guard timing
changes make whole-run hash comparison insufficient.
