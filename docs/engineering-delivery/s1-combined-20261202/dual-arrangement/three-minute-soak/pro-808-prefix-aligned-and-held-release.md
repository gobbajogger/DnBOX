# Pro comparison: align callbacks before diagnosing regressions

## 808 prefix: the new physical miss did not run the prefix

Four read-only native profiles captured the same base and peer-prefix v3 targets at physical edges 418 and 423. Each profile verified its own full minute baseline DMA prefix through two flips after the selected deadline and identical MIDI dispatch through that cutoff. Matching physical edges does not match the renderer's progress: at edge 423 the baseline closed callback 413, while v3 was finishing callback 419. The v3 callback 419 took 11.636 ms and missed the physical flip by 32 µs. Its three spans (256, 108, 148 frames) were all mode 0 and did not publish new prefix timing. A directly active prefix cost is ruled out for this particular miss; previous scheduling changes and image placement are not ruled out.

Callback 414 between the variants is a stronger match: same job IDs, natural 0x0B mask and spans of 256, 22 and 234 frames. It ran about six physical flips earlier in v3. Full callback took 11.510 → 11.155 ms. The first 256-frame segment's stage 1→2 elapsed time dropped from 1.576 to 1.272 ms; stage 2→3 rose from 1.441 to 2.085 ms, and stage 3→4 dropped from 1.059 to 0.411 ms. These are elapsed pipeline markers, not exclusive DSP costs. The full callback gain is real for this aligned ordinal; program-time and DSP state equivalence are not proven by job and frame shape. Do not equate this with the net same-edge count or apply a blanket prefix predicate to fix edge 423.

Observer evidence SHA-256 for base e418/e423 and v3 e418/e423: `f5ea95b39ad3adf0747bfbd98e10c504f68b24b3496efb5e31df067d2adb3cd5` / `a3b684775717dc0baecb7469aee2eb0aa30022f87174447e35fa362b1c819daa` / `51e1d77887b10e5f2365db310a2f1680831dede872387af1c50dd71787575725` / `17916d1ecc775bfb6777e3efc7194645731443c24610a42b44b6f41fbd849345`.

## Held #867/#900: narrower release-cache A/B

Same one-minute Pro stress tape as the held baseline, six held roots and wet effects per lane, both kits and BREAKs verified. Baseline → shared-cache → release-only:

| Metric | Baseline | Shared cache | Release only |
|---|---:|---:|---:|
| Peak render | 12.817 ms | 12.784 ms | 12.747 ms |
| Missed refills / 5,170 active | 3,990 | 3,984 | 3,952 |
| Firmware XRUNs | 2,008 | 2,004 | 1,991 |
| Guard | 1 | 1 | 1 |
| First 15 s | 1,041 | 1,037 | 1,030 |
| Second 15 s | 1,046 | 1,028 | 1,009 |
| Third 15 s | 946 | 957 | 940 |
| Last 15 s | 957 | 962 | 973 |

Independent agent verified RAM/DMA hashes and rescored all three captures. The 16 new net final-window misses are outside 50 ms following explicit note-off with damper up (both 22 inside). This does not rule out internally triggered release or earlier scheduling differences. Peak still exceeds 10.809 ms by 1.938 ms. Neither prototype is adopted; no target or quality cuts.

Release-only report SHA `c00599e115c11ec5100f748e54de7453a2d72bb0e4159aa890d3c4e189cafcae`; RAM `614345fddd40351ce79ad79103a8ea1ca077c319ac8ac08f29e17ac73e558046`; DMA `a4e83ce83f1594a3b55a296f5139e5d96e0ba63c0a044e3133f2c17aebcde8cf`; NOR `973817be699c92655c93920c658ed672e6ba91505ab0fdf179b39ea9e8ddcaf6`. Same diagnostic source as the authored release-only cross-check.

Next: capture base callback 419 near edges 428–429 for same-renderer comparison; separate build-placement and changed playback progression before applying a guard. Keep the 60-second comparison and release bar unchanged.
