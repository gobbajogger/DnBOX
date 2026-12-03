# Pro held #867/#900 release-cache cross-check

Same one-minute exact MIDI tape and arrangement as the pinned Pro heavy held #867/#900 baseline. Both Synth One lanes are wet and have six sounding roots at terminal readback. Both drum kits have all 11 rows triggered and all five BREAK loops are present. No guard, quality, timing, note, routing or workload changes were made to qualify the run; both versions still trigger the existing guard.

| Measure | Baseline | Cache + fallback placement |
|---|---:|---:|
| Peak render | 12.817 ms | 12.784 ms |
| Audio refills missed, active | 3,990/5,170 | 3,984/5,170 |
| Firmware XRUNs | 2,008 | 2,004 |
| Guard events | 1 | 1 |
| Four 15 s windows | 1,041 / 1,046 / 946 / 957 | 1,037 / 1,028 / 957 / 962 |

**This does not generalize the [authored ARP gain](pro-authored-release-cache.md).** The final two windows regress by 11 and 5, while the first two recover 4 and 18. The work remains 1.975 ms above the release bar. The independent re-score checked the archived RAM/DMA hashes, empty stderr, 256 exact tape packets and full DMA cadence. The candidate DMA arm moves approximately 13.3 µs earlier, so these are time-window comparisons, not physical-edge pairing. The combined variant is still diagnostic; no default or publication change. Keep the candidate and investigate use/overhead by voice lifecycle rather than interpreting a tiny aggregate reduction as a universal gain.

The same-cache Elite #827/#627 replay was restarted unchanged after the runner stopped at 4.7 s without a completed trace. That test is isolated from this comparison; no Elite result is claimed here.

- Baseline report: `a6544335c97b6b5a7550aab6033dda4d7f2a85c30f9dceb45d877dc7503cd9fb`
- Candidate report: `73a9bebfa2a5c88fffc0c347b9fd4bb6e70ceed64e708caff11ca33dba9d05f4`
- Candidate DMA: `cf36792770b3fbaa526d80e12dad3f75f0e39866d9ae6d58c235eec21dc21bbd`
- Candidate RAM: `3ac9a21e3c9edd17b1795578481349e8d09bd7ce16bf096811286a352a2418dd`
- Candidate NOR: `bf5436fbc8fc85f622aa6cafb0ad5dac97feceb8035c253cc8cdb55e64598d8c`
