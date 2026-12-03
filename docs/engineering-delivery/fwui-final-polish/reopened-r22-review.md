# Reopened R22 firmware UI review

Baseline firmware is `b826979f95dc48fbfee3eff7063744feb4b375b2` in [PR #1039](https://github.com/gobbajogger/DnBOX/pull/1039). Its consolidated ancestor is `f087d5edc1d17a691cd62f1ea93151be464f3011`. The branch incorporates the drum, header, and readout work from [#1031](https://github.com/gobbajogger/DnBOX/pull/1031) and [#1035](https://github.com/gobbajogger/DnBOX/pull/1035). Qualify navigation and real input against the integrated source when reconciling [#1025](https://github.com/gobbajogger/DnBOX/pull/1025), [#1026](https://github.com/gobbajogger/DnBOX/pull/1026), and [#1029](https://github.com/gobbajogger/DnBOX/pull/1029).

## Baseline coverage

The current geometry walker passed in both palettes, with 1,550 native frames, 43,322 audited text placements, and zero geometry findings per palette. Per run it walked 394 ordinary, 505 list, 518 help, 82 alternate-engine, 46 global, and five modal states. Its 249 raster checks cover active 808/909 controls. The results are scoped to reached host states and include injected pages and help. A separate native-route replay passed with 42 host frames and 33 exact archive matches. See the [geometry baseline record](reopened-r22-baseline.json).

| Gap | Required evidence |
| --- | --- |
| Boot, safe mode, calibration, updater and recovery | Replay the separate native startup and diagnostic routes at the same candidate SHA. Review their actual pixels and text hierarchy. |
| SMC, Clip Keys, pickup, toasts and overlay priority | Cover the controller dispatcher, physical context switches, expiry, simultaneous owners and both themes. Include narrow strips and retained underlays. |
| Alternate engine banks, help and edge values | Enter through the physical route and capture additional active states. The current alternate-engine sweep is idle, help uses the default bank, and the ordinary edge loop changes engine selection without sweeping each displayed value. |
| GREEN, AMBER, CYAN, RED, MONO and LIGHT | Review contrast across all six foreground palettes on actual adjacent RGB565 surfaces. Keep the full geometry sweeps for the default and light surfaces. |
| Glyphs outside active drum captures | Check a live atlas covering controls, transport, battery, warnings, modulation, navigation and controller glyphs at the sizes in which they ship. Add evidence for optical centering and role accuracy. |

The source-derived painter inventory currently stops at the Clip Keys small/full-canvas conditional layout. The geometry and startup captures are available independently. Closing the source inventory gap requires a branch-aware audit that preserves coverage of both render variants.

The nightly-direct profiles reproduced both native links at the baseline, with 52 B and 64 B of XIP free on Elite and Pro respectively. Both reported a 688 B pool margin after the 8,192 B reserve. The ordinary build command without the nightly-direct profile overflowed the pool on both models.

## Confirmed findings

- **TUNE misrepresents steady-pitch controls.** The 808 KICK and SNARE renders show the same falling, hatched contour as the 909 pitch sweep. The source confirms that the generic helper draws a fixed fall for voice lists, GLOBAL, Synth One OSC Tune, and Miami XMOD Tune. Preserve the real 909 KICK sweep, including its list variant, and retain a shared style with role-accurate steady-pitch or modulation displays elsewhere. A hit cue should stay visually separate from the saved tuning value. Repro frames are `view-01-part-01-voice-00-page-00.png` and `view-01-part-01-voice-01-page-00.png`.
- **Outer synth values crowd the panel edge.** Chicago OSCILLATOR `14%` reaches x234, leaving one interior pixel next to the x236 border. Miami XMOD DEPTH shows the same spacing issue at `55%`. Allocate at least four clear pixels inside the right edge for the longest rendered value. Keep the glyph and readout within their owning physical cell. Repro frames include `engine-0-part-2-page-0.png` and `view-01-part-02-voice-00-page-00.png`.
- **Dark synth focus is low contrast.** The Chicago selected-row edge measures 1.70:1 against its face in dark mode, versus 3.48:1 in light. Add a persistent inset focus marker with at least 3:1 against its adjacent material. Preserve the same location and reading order across themes.
- **Settings and performance styling compete for emphasis.** MIDI + CLOCK uses a strong focus fill, prominent rail, amber readouts throughout, and a separate performance header. Reserve accent for action, focus, alerts and established part identity. Align settings as an open list and mark the active one with a short inset rail. Use neutral primary ink for normal values and keep column positions stable so users can compare rows quickly. Repro frame is `global-section-0-row-00.png`.

## Proposed design for review

[Dark comparison](reopened-r22-dark.png) · [Light comparison](reopened-r22-light.png)

The comparisons contain native baseline frames and illustrative 240 × 240 proposals for a drum editor and settings. Proposed envelope and icon lines illustrate styling. Production retains source-driven shapes, units, input bindings, and live behavior.

- Use neutral surfaces, clear primary text, and accents with specific jobs. Use outlines only when they clarify an interaction or identify the currently editable target. Use spacing and alignment as the default for grouping. Remove most panel fills, reserve material changes for a distinct surface such as an overlay, and use a small rail to show which group or row owns the current input. Keep consistent screen-edge insets, primary baselines, and panel rhythm across page families. Let dense controller strips and diagnostic screens use layouts appropriate to their information.
- Keep each control's label, actual glyph, and value together. Center glyphs optically and align values to a common baseline. Use shared native antialiasing for text, diagonals, curves and rounded edges. Keep pixel-aligned grid rules and rectangular step markers crisp. [Apple HIG icons](https://developer.apple.com/design/human-interface-guidelines/icons)
- Use 4.5:1 as the numerical target for meaningful small text and 3:1 for meaningful indicators and focus. Measure quantized foreground and background colors and then inspect thin strokes at native size. [WCAG text contrast](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) · [WCAG non-text contrast](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html)

This review proposes the shared visual rules. Further native proposals and validation must cover controller, sequencer, engine, overlay, performance, and diagnostic families before the firmware lane can close.
