# MIX/WAVE and firmware layout review

The prior waveform, GR, and status panels made three readings from one signal look like separate controls. The new waveform uses the center of the page, with a narrow live gain-reduction rail to the right. WET GR and AUDIO LOAD share a baseline and leave room for GUARD. WAVE controls use a top divider and a small mark under the active knob label. The live plot and selected control remain visible together while editing.

[Dark before and after](mix-open-layout-dark.png) · [Light before and after](mix-open-layout-light.png)

The changes use the live scope ring and gain-reduction value. Both waveform bands render one sample snapshot. The MASTER keeps its peak-history write head and sampling cadence. Silence leaves space for the live waveform to occupy during playback.

## Page-family dispositions

The layout review combined the production host geometry walk with independent native inspection of representative routes. The test inventory covers all reached states. The visual inspection and physical-route coverage are partial.

| Page family | Finding and disposition | Native example ID |
| --- | --- | --- |
| MIX PARTS, MASTER and WAVE | Flattened the fader grouping and readouts. MASTER and WAVE retain the live GR rail and share status formatting with PARTS. PARTS keeps PUMP. WAVE uses the space between the old scope and readout cards. | `view-04-part-00-voice-00-page-00/03/04` |
| Drum MIX | Keep the existing selected fader and voice controls. Review longer active labels and the remaining shared strip boundary during the physical route sweep. | `view-04-part-00-voice-00-page-01/02` |
| FX | Removed per-row fills and the boxes around both bus readouts. One divider separates sends from status. The real send rails, stops and values place each control. | `view-03-part-04-voice-00-page-00/01` |
| HOME patterns and live steps | Removed passive status and body fills. Grid cells and part markers still identify the musical positions. | `view-00-part-00-voice-00-page-00`, `home-live` |
| BREAK voice, GEN and SEQ | Removed the busy frame around the voice waveform. Slice markers, current playback and physical controls still have distinct positions. GEN and SEQ use their grid and physical slots for grouping. | `view-01-part-04-voice-00-page-00`, `view-02-part-04-voice-00-page-00`, `view-08-part-04-voice-00-page-01` |
| Drum and synth voice banks | Current open layouts have clear parameter ownership. Keep the shared focus rail and actual engine graphs. | `view-01-part-00-voice-00-page-01`, `engine-0-part-2-page-0` |
| Drum and synth SEQ, generator pages | The step and piano grids use the available space. Sparse banks reserve the locations of unassigned encoders. Single-control strips still warrant a separate density pass. | `view-08-part-00-voice-00-page-00`, `view-08-part-02-voice-00-page-01`, `view-02-part-02-voice-00-page-00` |
| SONG | Removed passive row cards. A small rail identifies the selected row separately from the transport playhead. Empty space belongs to future bars. | `view-06-part-04-voice-00-page-00/01` |
| GLOBAL and parameter lists | Existing rows are open. Short GLOBAL lists still distribute entries for the available height. More compact grouping needs a layout that gives the resulting space an explicit purpose. | `global-section-3-row-00`, `global-section-5-row-00` |
| PERF | Metrics already use plain text. The broad strip for STALLS still warrants a density pass. | `view-07-part-04-voice-00-page-00` |
| Clip Keys and controller | Clip Keys now uses open field rows for SCALE, CHORD and ARP with a narrow focus rail. Controller strip separators communicate hardware ownership. | `clip-keys-page-1-field-2`, `clip-keys-page-3-field-8`, `smc-explicit-peek-pickup` |
| Help, action confirmations, startup and recovery | Improved the contrast of the YES action against its red fill. Retained the visible action boundaries and the intentional space around startup and recovery prompts. | `modal-clear-pattern`, `help-view-0-part-0-button-0`, `boot-safe-mode` |

Route IDs are from the geometry and painter inventories. The before-and-after images show actual firmware output at 240 × 240 pixels.

## Verification

- Both native builds and package integrity checks passed at `839fb758`. Elite and Pro had 68 B and 80 B of free XIP respectively, and 688 B of pool margin each.
- Geometry passed 1,550 frames per palette across all six palettes. The dark/light sweeps had zero findings. Idle scope space is treated the same way as idle history space in the dead-space detector.
- Thin tape replay matched direct raster output on both WAVE bands when the live trace crossed the seam. The host regression drove all four WAVE encoders and checked the focus marks and high-load guard. Clip Keys matched across full, banded and thin paths.
- Independent review checked native frames and 150 pixel-exact compositor comparisons across 1440 × 900, 390 × 844, and 844 × 390. [Viewport receipt](mix-open-viewport.json)
- Strict 360 MHz playback reached WAVE with the live trace while applying physical page and encoder inputs. Both models passed 971 scored refills with zero late or incomplete refills, xruns, or guards. Peak callbacks were 9,433 µs on Elite and 9,436 µs on Pro. [Playback frame](mix-open-playback.png) · [Playback receipt](mix-open-playback.json)
