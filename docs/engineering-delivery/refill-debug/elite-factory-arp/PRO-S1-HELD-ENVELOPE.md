# Wet Pro S1: prepared admission and exact held attack
Source control: `313404e9a8bc0fc3f62d8a0bd7da49c1cf2807d2`. Both Pro orders replay the same external note/transport tape for 6.5 s, with #867 and #900 holding six sounding voices per lane, active Delay and Room, and the existing shared percussion arrangement. Only local emulator inputs were staged. No device writes, flash programs or erases. This is not the 906-preset timed sweep or a release result.

The prepared observer preserved all six reference artifacts in both orders. Across the shared musical frame 204800, both presets use band-pass rather than the prepared low-pass route, and have other incompatible modulation. Broad admission to the prepared path would be incorrect. #867 is in the attack phase at that frame; all six voices can use the existing generic folded-envelope recurrence without crossing the transition during its 256-sample span. #900 already uses decay folding. See the prepared receipt SHA-256 `c901c598706d92baca8a3d340ed3f8409ad357a6b1d5d23c79b32caa5c102528`.

The cold control moves existing decay eligibility into a helper but doesn't extend it. The attack candidate extends only that helper for held six-voice band-pass spans; it does not change the per-sample recurrence. Both Pro firmware builds linked; the candidate has 1,528 B app flash headroom. The 906 factory plus 13 directed host PCM/state cases match the cold control exactly, with 492 directed attack admissions and no sparse admission.

| Bass A/B | Variant | Missed DMA halves / 496 | Firmware late | Peak | Same frame 204800 |
|---|---|---:|---:|---:|---:|
| #867 / #900 | stock | 146 | 73 | 12.655 ms | 12.461 ms |
| #867 / #900 | cold control | 153 | 77 | 12.695 ms | 12.510 ms |
| #867 / #900 | cold + held attack | 152 | 77 | 12.690 ms | 12.542 ms |
| #900 / #867 | stock | 161 | 81 | 12.788 ms | 12.788 ms |
| #900 / #867 | cold control | 161 | 81 | 12.802 ms | 12.802 ms |
| #900 / #867 | cold + held attack | 127 | 64 | 12.710 ms | 12.370 ms |

Guard active in all arms. S1 boundary state matches between arms at the sampled frame, modulo the proven recurrence-admission tag; all six #867 voices admit in both attack-enabled orders. DMA output streams are not identical in these impaired runs. The gain in reverse is real for this fixture, and front-order regressions vs stock begin with the cold control. This warrants separating the scheduling/placement interaction, not enabling the current patch or assuming attack folding only applies in one placement. The receipt lists exact missed halves; use musical callback IDs (not physical halves alone) for causal comparison. No release thresholds were relaxed.

The exact musical-frame join compares the cold-layout control with the held-attack variant only where both start/end S1 snapshots match and both remain six-voice. #867/#900: 101 matched frames, median +20 µs, five callback deadlines recovered and five newly missed. #900/#867: 97 matched frames, median −295 µs, 28 recovered and none newly missed. These are logical callback deadlines, not raw DMA edge counts. The independent scorer traced 498 physical halves per run; the first two prime the buffer, leaving the 496 scored in the table.

## Why the improvement does not carry over
A passive instruction-charge replay of musical frame 204800 preserved all six artifacts and every callback record in each arm. The shortcut removed 76,752 generic-loop instructions and 1,068,624 modeled ticks (~371.05 µs) from #867, identically on either core. #900 generic-loop work was exactly unchanged. With #867 on core 0, its saving was consumed by +381.93 µs of modeled charge in the wait for core 1. With #867 on core 1, the same shortcut reduced core 0's wait by 361.50 µs. These are emulator modeled instruction charges, not physical wall measurements, but the same-frame elapsed measurements agree on which order benefits. Keep the attack gain available for a paired experiment against the actual #900 peer bottleneck. No firmware default changed.

Raw charged-op receipt SHA-256: `5e1f67d9dbe61fbcdf024f588605fd64bf437fe72f4b268b3378b123bf930cf6`.
