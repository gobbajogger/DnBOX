# Original SRAM boundary and diagnostic-free bench, 2026-12-04

This is a draft-replay result, not a second historical baseline. The archived 12.887 ms / 304 failed refills result remains the historical reference. Keep the existing profile and flags reproducible. Do not enable the oscillator experiment, or promote the lean bench profile from these results alone.

Two separately tested changes:
1. Omit the inactive route-selector and ordered-commit diagnostic build switches. App flash free increased from 840 B to 1,960 B. That flag change is not timing-neutral on the unlike pair.
2. On the same lean profile, remove the temporary laboratory ordinary-RAM expansion and use the source's original pool boundary. Raw audio pool free increased from 8,112 B to 8,880 B; app flash free stayed at 1,960 B. Ordinary RAM is 99,520 / 99,840 B. This clears the 1,024 B flash and 8,192 B raw pool size checks. These are emulator-build checks, not hardware qualification.

| Pro replay and single intervention | Peak ms | Independent failed refills | New / recovered failure edges |
|---|---:|---:|---:|
| Dual #827, omit both inactive diagnostics | 14.720 → 14.654 | 352 → 351 / 669 | 0 / 1 |
| #867/#900, omit both inactive diagnostics | 12.713 → 12.650 | 269 → 260 / 1,074 | 30 / 39 |
| Dual #827, restore original pool split | 14.654 → 14.654 | 351 → 351 / 669 | 0 / 0 |
| #867/#900, restore original pool split | 12.650 → 12.650 | 260 → 260 / 1,074 | 0 / 0 |
| Dual #827, add broad quiet-phase shortcut to lean original split | 14.654 → 12.966 | 351 → 312 / 669 | 0 / 39 |
| #867/#900, add broad quiet-phase shortcut to lean original split | 12.650 → 12.713 | 260 → 311 / 1,074 | 80 / 29 |

Full raw PCM is byte-identical between the two lean builds on each replay (only the memory split changes). With the broader quiet-phase route, PCM first differs after the first physical refill miss on each replay. The first *new* #867/#900 failure is still edge 739. The new misses confirm the quiet-phase oscillator path does not become safe merely by reverting the temporary memory split. Separately, the diagnostic removal cannot be represented as a pure win merely because its *total* misses fell: it introduces 30 changed failure edges on #867/#900, which need matched-work investigation.

Strict SRAM admission passed (entry PC 0x01c0ec00 and active relocation witness; no reset; one DMA epoch). Static copied-code closure: 6,833 relative transfers for the lean/original split build, 6,847 with quiet phase, zero escapes. The XRUN and guard gates still fail. The lean/quiet peak is still 2.157 ms above the 10.809 ms target even for dual #827. This does not authorize a firmware release, hardware writes, or a change to the reference baseline.

**Fit-policy clarification:** The figures above remain measured historical headroom. The previously stated 1,024 B and 8,192 B comparisons are not current acceptance gates. Apply nonnegative XIP free bytes, 512 B usable pool margin, actual linker bounds, and the optional Bluetooth canary reservation only when enabled.
