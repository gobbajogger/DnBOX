# Room and Phaser guard carries over to the Pro held case

Same isolated Pro v2 binary as the authored cross-check, original 60-second #867/#900 tape, six held roots and wet effects on each lane, both drum kits and five BREAKs. Audited read-only emulator evidence; independent DMA and RAM re-score, same byte-for-byte event tape and zero virtual flash writes.

| Measure | Held stock | Specific Room/Phaser guard |
|---|---:|---:|
| Peak render | 12.817 ms | 12.346 ms |
| Active independent missed refills | 3,990 / 5,170 | 2,221 / 5,170 |
| XRUN | 2,008 | 1,127 |
| Guard events | 1 | 1 |
| Four 15 s windows | 1,041 / 1,046 / 946 / 957 | 549 / 569 / 536 / 567 |

44.3% fewer active missed refills and 471 µs better worst render, with all four windows improving. The authored case had already shown 75.3% fewer and 482 µs better. These comparisons support the specific guard across two Pro routes, not qualification: held peak remains 1.537 ms over 10.809 ms, and both misses and guard remain. Native asynchronous recovery, physical playback, lane swaps, and the full release matrix have not passed.

Held report SHA-256 `ffeec411ffd73ac663854d1425b234a0ec99847f4d87cda8e23cf6771762290a`; DMA `3264c11282eae6b8ce9a71b9d12f366eec91534a8225a102c8b100c5feb6fe1d`; RAM `0ea1cd717143c3050cd135c3ac0df292543537fa3db52d0c333a3afdb9315296`; NOR `9c2da32adab90b49a8ff140e546d67732a12dab8c36ea908b625591b898be57b`. Native object, ELF and package pins are the authored v2 pins. Only guest project sector 0x9f000 differs relative to the authored variant.

Next uncombined cross-check: pinned Elite #827/#627. Its fresh unmodified Synth One object has already matched the pinned baseline byte for byte; the candidate build and replay remain separate. Continue reducing the remaining maximum without dropping quality, voices or changing the gate.
