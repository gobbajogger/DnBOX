# Old #867/#900 control on the corrected peer reference

The [targeted diagnostic](OLD-DSP-STOP-CAUSAL.md) isolated an emulator early exit. This follow-up runs both unmodified firmware images on the **same** corrected strict reference, not one image on each emulator. It is a short replay of the older held-note reproduction, not the normalized full-wet preset probe or a hardware result. The original Bluetooth controller, projects, exact tone/timing tape, both image and linked map hashes, flash stability and the independent capture clock are all checked.

| Pro A / B | Peak stock → cold K0 candidate | Firmware late | Independent missed halves | PCM observation |
|---|---:|---:|---:|---|
| #867 / #900 | 12.651 → 12.670 ms | 73 → 71 | 144 → 141 of 496 | First differing captured half 389 |
| #900 / #867 | 12.787 → 12.801 ms | 81 → 81 | 161 → 161 of 496 | Entire captured PCM identical |

The old observation of one more independent miss with the candidate did **not** reproduce on this corrected reference. The 19/14 µs peak increases are still present in these short replays; the candidate did not improve every metric. Both orders use guard in both images. Six sounding notes and both wet returns are present, but the first observed fully wet six-plus-six callback already has guard applied in all four cases, so this does not qualify the unmitigated heavy load. No timing from the previous emulator is credited as a firmware improvement. Do not promote the candidate without a corrected, matched replay of the actual #303/#649 heavy target and wider one-minute coverage.

The [launcher](replay-old-strict-peer.sh), [serialized driver](run-old-strict-peer-ab.sh) and [scorer](score-old-strict-peer.py) use the corrected binary SHA-256 `4e27cbd65e6b5643f7f25978fa6b8e263f7d037e72cca3465dd5e52205eeaa13`. The [validated receipt](old-strict-peer-sealed.jsonl) rechecks the model-clock edges, intact stored project and staged controller; earlier aborts/artifacts from other runner versions are not inputs.
