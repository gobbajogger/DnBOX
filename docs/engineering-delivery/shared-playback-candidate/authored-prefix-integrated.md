# Shared candidate now includes the order-neutral authored 808 prefix

The opt-in test stack now includes Room tiles + generic Synth One grouping + the order-neutral authored 808 prefix. No eligibility expansion to unsplit-kit routes: it runs only on 256-frame 909+808+one Synth One stretches with active low/mid toms. This is a separate fit/acceptance lane from the experimental private-render/ordered-commit scheduler. The firmware defaults, legacy Bluetooth controller, sequence behavior and original bus addition order remain intact.

Same sealed current Pro fallback image, configuration and input, same DMA arm and observed MIDI timing in the aligned matched comparisons:

| Presets A/B; peer mask | Failed refills off → on | Peak off → on | Positive mode3 spans |
| --- | ---: | ---: | ---: |
| #35/#38; 0x0B | 198 → 136 | 12.879 → 12.694 ms | 198 |
| #38/#35; 0x07 | 235 → 178 | 13.121 → 12.898 ms | 192 |

In each case recorded PCM first differs at physical half 116, after the control’s first failure at edge 114. That is not evidence that the underlying optimization sounds worse. Existing guard still activates; no release claim. This resolves the hardcoded-lane admission for the tested authored routes, not the general preset-order gap.

The opt-in combined Pro image already links at 550,184 B with 2,488 B XIP headroom, 68 B static SRAM headroom and 10,160 B pool margin; 19 locked settings pass. Combined paired replay in progress at this checkpoint, and a broader natural-route/authored/Elite retest remains. The flag is in `shared-candidate-flags.txt`; source includes the opt-in code. Apply `authored-group-source.patch` only when restoring from the earlier immutable lab recipe without this source change.
