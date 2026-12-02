# Firmware UI polish evidence

The [R22 design guide](../../design/UI-SOURCE-OF-TRUTH.md) and [defect test specification](../../design/UI-DEFECT-TESTS-SPEC.md) define the layout, control ownership, and visual checks. This lane uses the approved shared TUNE shape from [#1031](https://github.com/gobbajogger/DnBOX/pull/1031). The value, unit, and applicable hit cues still come from the control's bound instrument.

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
