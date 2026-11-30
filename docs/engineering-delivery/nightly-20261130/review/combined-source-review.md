# Combined idle, direct Synth One UI and display review

Reviewed source: `8de950cef9358805f79a0e0811f947d8e2b99512` (root reports published source checkpoint `e747e874cffb3c0fd96d5a06f3e719d0243768e6` has the identical tree). No static integration blocker was found in the six changed production files.

The idle DSP file exactly equals PR #1022; SMC and direct Synth One control header exactly equal PR #1021; the canvas replay/header exactly equal PR #1020. The shared `ui.c` difference from #1021 is only the display command-hash stride/array sizing hunk. The two idle helper calls use the corrected absolute XIP-entry form; final native relocation remains a separate required check. Display cache hashes include captured records and text, background, theme, geometry and font-data state; tape alignment padding is deterministically zeroed. Existing input invalidations and cold popup redraw behavior remain intact.

## Independent cross-feature regression

The original direct-UI fixture did not enable tape/thin/DMA rendering. The original playback-raster fixture enabled those flags but visited default 909/303 panels, not the new direct Synth One banks. The portable `ui_synthone_tape_test.c` / `.sh` pair closes this specific coverage gap using the actual merged production UI and full host engine/project/sequencer fixture.

Run from an independent source copy at the reviewed commit:

```sh
sh tests/host/ui_synthone_tape_test.sh
```

The harness exercises all **31 banks × 2 parts × 2 themes = 124 panels**, with **1,488 complete framebuffers and 392 live edits** during playback. Separate fresh processes run the same deterministic inputs and audio/UI schedule in cached and forced-repaint modes. Production flags are `X0X_UI_SMALL_CANVAS=1`, `X0X_CANVAS_TAPE=1`, `X0X_CANVAS_TAPE_FINAL=1`, `DNBOX_UI_TAPE_THIN_RASTER=1`, and `DNBOX_UI_TAPE_DMA_OVERLAY=1`, plus the same Synth One/direct UI fixture flags as the existing direct test.

**PASS:** all 1,488 frame hashes match. Both runs report zero tape rejects. The cached path rasterizes 89,322 rows and sends 6,856,128 LCD pixels; forced repaint rasterizes 357,360 rows and sends 85,766,400 pixels. These are host rendering work counts, not target latency measurements.

The script copies UI/replay source into its output directory and adds only a row counter plus a runtime negative-control return to the copied command hash. The normal two modes retain the exact hash calculation. A third fresh process deliberately returns a constant hash: stale frames are detected by the same framebuffer oracle. This establishes sensitivity to missed redraws. Production files are never edited by the script.

The retained frame SHA256 is `70b0d54483fd5b1d4fd9c5812d4cf79ec868b136f9f2a08924b44753a7fcd46b`. The negative control differs on 1488 frames. Full frame hashes, logs, summary JSON and source hashes accompany this report.

## Boundaries

This is focused source/render integration evidence. The audio scheduler is deterministic and the host load guard is fixed to zero so wall-clock host performance cannot change UI state. Input helpers advance directly to their next explicit edge, then start the next 16 ms audio/UI slice. It does not establish target timing, physical LCD behavior, full audio parity, or all-heavy zero-dropout performance. Final Elite/Pro build, native playback and package checks are root-owned. An additional SMC cache optimization is reviewed separately and must use fresh final binary evidence.
