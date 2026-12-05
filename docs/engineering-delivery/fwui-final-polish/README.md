# Firmware UI polish evidence

The [R22 design guide](../../design/UI-SOURCE-OF-TRUTH.md) and [defect test specification](../../design/UI-DEFECT-TESTS-SPEC.md) define the layout, control ownership, and visual checks. TUNE uses the shared R22 glyph style. The displayed curve, value, unit, and hit cues follow the bound instrument. The falling contour belongs to the real 909 KICK pitch sweep.
[Current firmware audit and verification](final-audit.md)
[Adaptive bass SEQ keyboard and chord rendering](bass-seq-roll.md)

## MIX/WAVE follow-up

The waveform layout, broader page review, before-and-after images, and playback evidence are in the [MIX/WAVE layout review](mix-open-layout.md).

## Flat firmware checkpoint

The owner approved an open layout with small focus rails. [Design review](reopened-r22-review.md) · [Dark before and after](flat-firmware-dark.png) · [Light before and after](flat-firmware-light.png)

The five pairs of example frames use the production host renderer at native 240 × 240. The [screen index](flat-firmware-screen-index.tsv) gives the route family and decoded pixel hash for every reached frame. The complete [dark](flat-firmware-dark.tar.xz) and [light](flat-firmware-light.tar.xz) archives each contain 1,550 native PNGs. The firmware opens drum and synth banks, removes per-row settings cards, and keeps a boundary for the shared physical controls. Steady tuning shows a level and 909 KICK TUNE keeps its engine sweep. The glyph atlas shades diagonal steps while leaving straight edges crisp.

| Evidence | Result |
| --- | --- |
| Firmware source | `a5af30960b2086d307837d35af52d3cbb2024faa`. The follow-up `09dc8f2d` changes the AMP test only. |
| Geometry | 1,550 frames per theme, zero findings, 249 active 808/909 glyph raster checks per theme. |
| Additional palettes | The same host geometry walk passed 1,550 frames each in Amber, Cyan, Red, and Mono. This checks geometry with their actual palette tokens. |
| Glyph fixture | 342 mapped slots across 96 pages. The new native raster check rejects hard-edged diagonal pictograms at scales 1–3 and keeps the square stop icon crisp. |
| Painter inventory | Both Clip Keys canvas variants are indexed. The host run passed 1,705 frames, including all 17 Clip Keys field states, and observed 112 of 164 renderer entries. |
| Startup and recovery routes | Startup passed 18 named host states. Recovery passed 42 host frames, with 33 exact archived pixel matches. |
| AMP fixture | 170 focused graph and focus checks passed. Missing and static graph controls were rejected. |
| Independent browser review | 192 pixel-exact comparisons across both revisions and themes at 1440 × 900, 390 × 844, and 844 × 390. The LCD remained visible in every case. |
| Canvas replay | Playback raster, Clip Keys render, and Synth One tape tests passed. |
| Strict playback with navigation and encoder input | Both models passed 971 scored DMA refills with zero late or incomplete refills, xruns, or guards. Peak callbacks were 9,426 µs (Elite) and 9,442 µs (Pro). [Playback receipt](flat-firmware-playback.json) |
| Native links | Elite 84 B and Pro 96 B free XIP. Both retain 688 B pool margin above the 8,192 B reserve. Both native package integrity probes passed. |

The geometry report only covers the states it reaches. The full painter inventory, remaining physical routes, exhaustive contrast and glyph-by-glyph inspection, full integration gate, and device checks remain open. No release or integration merge is represented by this checkpoint.

## Native renders

The dark comparisons use the stacked draft [`4dd23698`](https://github.com/gobbajogger/DnBOX/commit/4dd236988a945f409d68c57cf6bef8b8999b218d) and the lane's host renderer. Each full frame is 240 × 240. The Clip Keys samples show the settings and bottom-strip regions at their native dimensions.

![Native dark 909 AMP, GLOBAL, FX and MIX before and after](before-after.png)

![SMC BREAK and Chicago screens and Clip Keys settings in both themes](controller-and-clip-keys.png)

## Reproduction

Run the geometry walker with a fresh output directory per palette. It records the reached screen inventory, semantic text, and geometry report. The SMC strip test drives the production control dispatcher and verifies the labels and values against the real framebuffer. The Clip Keys test compares the full and banded renders in each palette.

```sh
python3 tests/ui_geometry/run.py --output /tmp/dnbox-fwui-dark
SMC_UI_LIGHT=1 python3 tests/ui_geometry/run.py --output /tmp/dnbox-fwui-light
X0X_S1C=1 X0X_SYNTHONE_PATCH=1 sh tests/run_tests.sh \
  ui-settings-sections ui-fx-feedback-context ui-drum-amp-graph \
  ui-drum-tune-role smc-strip-words ui-clip-keys-render \
  ui-header-context-toast ui-readout-clear ui-playback-raster ui-synthone-tape
```
