# Recheck of changes previously blocked by waveform evidence

Judge source changes on clean, matched musical frames, not on a damaged DAC stream alone. Independent DMA, XRUN and overload-guard evidence stays separate. A waveform difference is not an audio regression unless there is audible degradation or a demonstrable musical/behavioral change.

| Archived candidate | What the archive establishes | Disposition |
| --- | --- | --- |
| [Silent Synth One sub oscillator](../s1-combined-20261202/guard-onset-profile.md) | 52 µs better and exact DAC in the historical guard-off diagnostic. Guard-on DAC first differed between the two guard onsets. | Reopened with guard intact. Preserve phase, route and all audible paths. |
| [808 meter fusion](../s1-combined-20261202/dual-arrangement/refinement/README.md) | ~70 µs better, exact full-kit host proof over 33,600 spans. The Elite native DAC first differed after the earlier guard activation. | Reopened. Current 808+909 pair is not an integration win. |
| [909 diode-coordinate calculation](../s1-combined-20261202/dual-arrangement/three-minute-soak/tom-stick-one-minute.md) | 3,990 → 3,868 missed refills and 12.817 → 12.764 ms, one earlier Pro minute. Clock phase and damaged capture differ. | Isolated retest in progress against current comparison anchor, not credited as a combined gain. |
| [Inline delay codec](../s1-combined-20261202/dual-arrangement/pair-657-900/kind0-dispatch-tag/xl-delay/README.md) | Host exact; guard onset changed, but dual #827 worsened 294 → 301 independent failures. | Not a waveform rejection; don’t revive unchanged. |
| [Elite oscillator scalar](../../perf/cross-stress-audit-20261203/active-voice-frontier/osc-scalar-elite/note52/README.md) | Differences occurred even with zero misses and no guard. Note 52 reached the renderer one 512-frame buffer later on the original input. | Genuine timing regression. Don’t promote unchanged or compensate by changing the MIDI stimulus. |

## Existing-Bluetooth fallback Pro: 808 meter fusion + 909 diode-coordinate

The pair links at 550,088 B (+48), unchanged ordinary SRAM and pool. Both candidates preserve the existing Bluetooth stack. Same XIP-fallback benchmark scope as the Room comparison; no active-radio or physical qualification. The heavier pairs had explicit 808+B route in all 422 measured dispatches; the lighter #900/Chicago scene used its natural route.

| Scene | Peak | Failed refills | Notes |
| --- | --- | --- | --- |
| #867/#900 | 13.690 → 13.643 ms | 350 → 350 of 353 active | Different DMA arm phase; two MIDI out messages logged +1 ms. |
| #900/#867 | 13.621 → 13.490 ms | 350 → 350 of 353 active | Different DMA arm phase; complete PCM byte-identical. |
| #900/Chicago | 11.789 → 11.826 ms | 8 → 8 of 466 | Complete PCM byte-identical, same numbered failures with different arm phase. |

Each arm activated guard; XRUNs stayed 175 on heavy or 4 on the lighter scene. No change selected: no recovered refills, and the lighter peak regressed. Neither a larger damaged difference nor byte identity is a substitute for the timing result. No causal per-edge comparison is claimed across different DMA arm phases.
