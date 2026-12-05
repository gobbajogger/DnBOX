# Native firmware UI audit

This pass continues PR #1039 from `b938cb6f`. Its approved open R22 layout sets the visual direction. Shipping 0.0.26 at `94197fc8` provides matched-input behavior for features that existed in that build. The renderer inventories distinguish production input replay, native painter fixtures, and device-only evidence.

[Native before and after](contrast-native-before-after.png) · [Native pictogram atlas](pictogram-atlas-native.png) · [R22 design contract](../../design/UI-SOURCE-OF-TRUTH.md)

## Changes and reference decisions

| Area | Finding | Disposition |
| --- | --- | --- |
| SMC held FX and fill | Fixed teal surfaces inherited LIGHT's dark text. The held FX chord and name measured 1.14:1 and the requested fill roll 1.17:1. | Pair R22 LIGHT faces with LIGHT ink and the controller's existing semantic accents. Keep the established palette of the five dark themes. |
| Bass SEQ, GEN and ARP SEQ | A faint wash marked the playhead, including when the sequencer reached a rest. Ordinary LIGHT note bars fell below 3:1. | Place a light or dark primary-ink marker above the pitch grid and increase LIGHT note ink strength. Preserve the pitch range, grid, note lengths, accents, and chord ownership. |
| Shared pictograms | The earlier renderer blended a single corner pixel per step even when scaling a glyph to 18 or 27 px. | Cover the whole diagonal corner at each supported size using the shared compositor. Keep original opaque runs and straight edges. The atlas shows all pictogram IDs, including the intentional empty ID, at each scale on the dark and LIGHT base surfaces. |
| Drum and engine banks | #1031 copied the 909 KICK's falling contour into steady-pitch controls. Earlier synth captures show value crowding and dark selection at 1.70:1. | Keep the already-integrated #1039 role-specific steady tuning, real 909 sweep, inset values, and focus rails. Match shapes to actual engine state and compare like controls at native size. |
| Settings, MIX/WAVE, HOME, FX and SONG | Old boxed groupings made related status readings appear to be separate controls and competed with the currently editable item. | Keep the open #1039 groupings, consistent baselines, and interaction boundaries where controls need them. |
| Toasts and roll readouts | The older header removed routine context on status updates. The lower bass readout left clipped side strips. | Retain #1035 context slots and full-width clear on the current firmware. Treat synthetic BREAK GEN as an injected renderer case. Both physical and controller navigation reserve GEN for bass. |

[Earlier findings](reopened-r22-review.md) · [MIX and WAVE layout review](mix-open-layout.md) · [0.0.26 behavior reference](https://github.com/gobbajogger/DnBOX/blob/22a34d6e/docs/lanes/fwui/current/reference-026/qualification/README.md)

Shared spacing, grouping, and typography follow the Apple layout and type guidance. Contrast uses the WCAG2ICT benchmarks of 4.5:1 for ordinary text and 3:1 for essential non-text indicators. Gray coverage and edge quality are evaluated at 1× on RGB565 output. The text walker measures the pixels already present beneath opaque glyph samples and reports low-contrast labels for review. Graphics, transitions, and controller layouts have separate assertions and captures.

[Apple layout](https://developer.apple.com/design/human-interface-guidelines/layout) · [Apple typography](https://developer.apple.com/design/human-interface-guidelines/typography) · [W3C WCAG2ICT](https://www.w3.org/TR/wcag2ict-22/) · [FreeType glyph rendering](https://freetype.org/freetype2/docs/reference/ft2-glyph_retrieval.html#ft_render_glyph)

## Verification at firmware commit `6859b9316439b3fe382d5912300eb5785cd28d30`

- Both nightly-direct packages link and pass the package integrity check. Elite and Pro have 56 B and 68 B of free XIP respectively, down 12 B each from the PR baseline. Both have 688 B above the 8,192 B pool reserve. The first implementation overflowed by 152 B on Elite. Shared overlay painting and a smaller atlas loop recovered the space without changing the corrected comparison frames. [Native receipts](native-fit.json)
- At 360 MHz, each exact image passed 971 scored DMA refills with zero late or incomplete refills, xruns, or guard activations. Peak callbacks were 9,460 µs on Elite and 9,450 µs on Pro, compared with 9,458 µs and 9,436 µs on the baseline in the same replay. Both LCD captures reached MIX/WAVE with live audio. [Strict playback receipt](native-playback.json)
- The native piano-roll test passed 2,441 direct and 2,650 thin-tape checks, matched cached and forced redraws, and rejected all four runtime mutants. The additional step-lane test passed 2,451 checks at the candidate and baseline and rejected a one-pixel lane shift. The SMC contrast test passed 133 checks in all six palettes. In the isolated footer-palette test, the 15 dark frames matched the prior color treatment byte for byte. LIGHT held FX and queued fill ink measured 15.41:1, and the dimmed replaced-effect cue measured 8.59:1.
- In the ordinary screen walk, each palette reached 1,550 geometry frames and measured 37,141 visible text samples. It reported zero geometry findings and no measured text below 4.5:1. The dedicated controller tests measure overlays outside that walk. [Six-palette geometry and contrast receipt](geometry-contrast.json) Common text, glyph and control states are also reviewed at 1× through screenshots.
- The exact production-tape route replay captured 16 keyboard/SMC input frames and 18 fixture-RAM Clip Grid and Clip Keys frames, with 182 assertions. The saved inventory verified 1,705 distinct snapshots and 43,322 text checks. It observed 113 of 165 renderer IDs, and the production-canvas replay brought the combined observed count to 138. The baseline audit accounts for all 52 originally unobserved entries through added input, startup/recovery replays, alternate-build captures, fixture RAM, or source analysis. The exact startup and recovery tests passed 18 and 42 states, respectively. The alternate-build captures have their own scope. [Production route receipt](production-routes.json) · [Saved inventory receipt](inventory-verification.json) · [Renderer dispositions](../../../tests/ui_inventory/renderer-audit.md)
- Independent review checked the new native playhead, pictogram and controller frames. For six representative frames, the published emulator shell matched native LCD RGB on Chromium at 1440 × 900, 390 × 844, and 844 × 390. [Viewport receipt](contrast-viewport.json)

To reproduce the main focused host checks:

```sh
sh tests/run_tests.sh host-build composed-ui-identity smc-caption-geometry \
  smc-panel-contrast ui-shared-glyph ui-seq-piano-roll ui-header-context-toast
FWUI_PALETTE=5 python3 tests/ui_geometry/run.py --output /tmp/dnbox-light-audit
python3 -m unittest discover -s tests/ui_inventory -p 'test_*.py'
```

The focused host build and composed UI identity checks pass in isolated runs. Full host qualification remains open. Clean baseline and candidate runs reproduce the same failures in `ui-theme` undo, `storage-warning` reset, and the `smc-buttons` extracted harness. The package test also reproduces the baseline loader fixture’s old FDATA address assertion. Physical-device validation remains with the owner. The native package and emulator evidence use nightly-direct. The ordinary stock profile previously exceeded the pool, and the physical LCD and its transfer timings require device evidence.
