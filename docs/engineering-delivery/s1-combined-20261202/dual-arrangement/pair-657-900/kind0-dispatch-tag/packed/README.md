# Exact packed generic oscillator dispatch (experiment; do not enable)

Apply `packed-after-kind-tag.patch` on top of the sibling `k0-kind-tag.patch` with the same native flags and existing 808+Room base. The current implementation packs ordinary nonnegative kinds with BLE, tags only the kind-0 positive morph, and keeps negative raw and unordered/nonpositive behavior. Refresh the cache at entry and moving I1/I2 updates, before worker copies. Neither oscillator phase nor gain, oscillator/filter/FX math, quality, queue or release limits change. The generic tagged path is host-compared against the earlier kind tag (and that tag against the base); the clean native case also matches the earlier 808+Room DAC.

Exact Pro and Elite native ELF SHA-256:
- Pro `1adb2958555d3bb0051d951a8a7831c4683bc369f01a397c5360a008cf3d4712`: 260 B app flash free.
- Elite `c3d841c8637f0725fd11136d7c949b7bdd887174f520ba01954d1649e3c56243`: 252 B free.
- Both: 8,880 B actual pool free (688 B above the 8 KiB reserve); 51,008 B permanent and 84,816 B delay-backed code; zero new queue and 6,976 passing copied-code transfer checks.

Host harness: `bash host-run.sh <kind-tag-checkout> <packed-checkout> <906-preset-pack> <new-output-dir>`. Input pack SHA-256 `d5e003e878ab46d6051d6cff16be557fbdfde7fccaa9255e4217bb5ffb51fa43`. All 906 entries plus 13 directed patch changes match stereo PCM and active synthesis/audio state (excluding the intentional cache representation). 8,192 extra raw-vs-packed cases include negative raw IDs, signed zero, NaN, phase wrap and sub-band crossings. Host test disables the native asynchronous worker; native validation below is independent.

## Both models, strict 8.5 s full arrangement

| Fixture | Pro: peak ms / XRUN / failed DMA | Elite: peak ms / XRUN / failed DMA |
|---|---:|---:|
| Dual #827 | 12.887 / 152 / 304 of 669 | 12.883 / 152 / 303 of 669 |
| #657 + #900 | 12.984 / 163 / 323 of 669 | 12.971 / 162 / 323 of 669 |
| Dual #900 authored ARP | 13.749 / 164 / 327 of 668 | 13.739 / 164 / 327 of 668 |
| #827 + Chicago | 10.290 / 0 / 0 of 671 | 10.292 / 0 / 0 of 671 |

The original 808+Room dual #827 was 13.394 / 13.396 ms and 175 XRUNs per model; the prior tag was 13.127 / 13.124 ms and 170. #827 + Chicago has no guard activation and byte-identical DAC versus base on both. All three dual workloads still activate the guard. Independent workload checks verified both drum kits hit all 11 rows, nonzero BREAK output, five installed loops, both active Delay and Room, six gated/staged voices per Synth One lane, and both authored #900 arps fired, with six real arpeggiated pitches in terminal captures. Terminal snapshots do not assert that 12 voices are independently observed at every DMA half. No bit-identical native claim for dropped dual captures.

Sustained dual #827 at +5 ms, 24 s: **Pro 12.907 ms / 731 XRUN / 1,459 failed**; **Elite 12.890 ms / 732 XRUN / 1,460 failed**; both guard-active, each 2,005 independent refills scored. There is no same-phase 24 s d8room dual #827 baseline in this checkpoint, so no comparative gain is claimed for this one. Initial exact packed Pro #627 + Chicago (8.5 s) was 11.144 ms, 0 XRUN and 0/671 DMA failures, but still tripped the guard.

Cold-bias sibling patch, not combined with packed: Pro 24 s at +5 ms, #827 + Chicago 10.510 ms, 0 guard/XRUN/failed in 2,007 refills and exact baseline DAC; unlike #657+#900 12.941 ms / 762 XRUN / 1,519 failed, vs base 12.874 ms / 783 / 1,566, guard still active. This is not a uniform timing improvement; see `scores.json`.

## What remains on the exact Pro dual #827 peak

Passive stage and op-cost observers matched raw DAC, independent DMA trace, terminal RAM and virtual NOR to the unobserved same-image run. At matching 184+72+256 fragments on the same 0x0a route, packed vs prior tag: A ready 258.62 µs sooner, B ready 242.03 µs sooner, cumulative mix and tail ~229–232 µs sooner. This is not a gain traded from one core to the other. The packed peak has 1,055.65 µs from A-ready to B-ready; removing that entire late interval would still leave 11.831 ms, versus 10.809 ms. The selected DSP op-charge model has C0 10.2848 ms and C1 11.1236 ms of charged operations before stalls; a perfect balance of this subset would leave only 104.8 µs for all omitted service and dependencies. This is an optimistic subset bound, not a qualification score or a measurement of physical hardware.

Result: independent failures and guard still reject the dual cases. Keep experiment opt-in; no Nightly, no changes to the 160-row release matrix, no physical writes.
