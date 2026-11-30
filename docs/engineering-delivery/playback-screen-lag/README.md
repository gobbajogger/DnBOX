# Playback display lag — 0.0.31 candidate

The screen repeatedly rasterized unchanged content while audio occupied most of the foreground core's time. The thin renderer rebuilt every six-row slice and hashed all of its pixels before it could skip a transfer. A stable 909 parameter screen rebuilt 220 rows and sent no pixels; a stable controller popup rebuilt another 82 rows.

This candidate fingerprints the recorded drawing commands for each 16-row tile band before rasterization. An unchanged band now needs no font decoding, drawing or pixel hashing. A changed band still uses the original 16×16 pixel hashes and bounded DMA, so different commands that produce the same pixels do not cause a transfer. The warm controller popup uses that same path instead of an additional full-strip raster/hash pass.

The key includes clear color, light/dark rendering, fallback-font state and band coordinates. Record padding is initialized before it is hashed. Existing force redraw, popup ownership and input-during-transfer invalidations remain authoritative. Audio scheduling, DSP, SPI rate, firmware version and pool reserve are unchanged.

## Source and scope

- Published baseline: [`2743ed2dd109fb4ae555466b6134ef437923bef7`](https://github.com/gobbajogger/DnBOX/commit/2743ed2dd109fb4ae555466b6134ef437923bef7), the source of the 0.0.31 test packages in the Nightly catalog.
- Production diff SHA-256: `6d02efac95b7986ea9e85249ce410fd701c1dfafbf82e8da89502ffae6e036e5` (`git diff 2743ed2 -- firmware`).
- [Exact source and linked-image hashes](source-and-builds.json).
- The results below are host and strict-emulator evidence. Physical panel cadence and input-to-visible-pixel latency have not been measured.

## Playback measurements

Both models ran the same six held notes, Synth One program 518 with Delay and Room, Chicago, all 11 rows in both drum kits, BREAK and mixer delay send 85. The comparison uses the public canonical emulator at `d4afcda318d3e66decfc51bf6e24b2272f6bc86b`, the archived DMA witness and the existing 360 MHz direct-DMA configuration. Earlier diagnostic results from a different sixteen-tick emulator are excluded from this table.

| Measurement | Elite baseline → candidate | Pro baseline → candidate |
|---|---:|---:|
| Sustained UI frame starts/s, seconds 8–24 | 17.50 → **27.125** | 17.625 → **26.875** |
| Median frame-start interval, seconds 4.50–7.96 | 62 → **22 ms** | 71 → **22 ms** |
| 95th percentile frame-start interval, same window | 116 → **96 ms** | 116 → **94 ms** |
| Worst interval, same window | 125 → **115 ms** | 127 → **115 ms** |
| Peak audio render | 9.795 → **9.808 ms** | 9.790 → **9.820 ms** |
| Minimum final-write margin before bank flip | 1.818 → **1.804 ms** | 1.822 → **1.795 ms** |
| Valid scored refills in each 24-second run | **2,005 / 2,005** in both | **2,005 / 2,005** in both |
| Late/incomplete refills, writes to active banks, firmware xruns, load guards | **0** in both | **0** in both |

All 1,550 completed audio banks beginning after six seconds contained audio in each candidate run. Idle median and 95th-percentile intervals remained 16 and 17 ms on both models, and idle screen images were byte-identical. Elite's modeled LCD wire occupation was 1,719 ms in both 24-second runs. The improvement is in foreground rendering work. Dense playback can still produce an occasional longer frame interval; this is not a claim of constant 60 fps.

[Machine-readable measurements](measurements.json) include runner, observer, ELF, PCM and trace hashes. [Raw DMA witnesses and logs](emulator-evidence.tar.xz) retain the four 24-second runs and shorter observed comparisons. The host-only counter observer produced identical guest RAM, PCM and DMA output to the unmodified emulator on the comparison input. Timestamp measurements count firmware frame starts at millisecond resolution, not completion of the physical LCD scan.

## Regression and visual checks

The new `ui-playback-raster` registration exercises the real app, renderer, input dispatcher, sequencer and framebuffer. The test runner counts actual raster rows in a temporary wrapper without adding production instrumentation.

| Route, 100 playing frames | Raster rows before → after | LCD pixels sent, unchanged |
|---|---:|---:|
| 909 parameter page | 24,164 → **608** | 12,032 |
| Chicago parameter page | 23,982 → **244** | 4,192 |
| 909 sequencer | 17,625 → **3,650** | 69,040 |

The regression failed before the fix on unchanged panels and again on the separate unchanged-popup case. The final run passes **45 assertions** and **300 frame-by-frame comparisons** against forced redraws. The same 300 frame hashes also match the published baseline. Tests cover changed and occluded commands, a sparse edge tile, variable-length text, poisoned alignment bytes, background, theme, fallback fonts, forced invalidation, popup restoration and a real keyboard event arriving during a lower-band transfer.

Independent review traced all 14 recorded drawing operations and compared **1,020 more frames** across seven views, all five parts, page transitions, all six palettes and popup activation/cancellation. Baseline warm, baseline forced, candidate warm and candidate forced runs all produced SHA-256 `d660d947874ac2fa87cd49c3df47fff09127d8439ff719bce6e470219630f167` for the sampled frame-hash stream, with no rejected tapes. The visual comparison fixed the host render-cost clock because the mixer displays that timing value. [Review harness](visual-walk.c) · [Frame hashes](visual-frame-hashes.txt)

Run the focused checks from the repository root:

```sh
sh tests/host/ui_playback_raster_test.sh
sh tests/host/lcd_bounded_test.sh
```

The broader host suite completed with **493 passed, 64 failed and 2 explicit not-runs**. All 59 scenarios passed. Every failing registration also fails on the unchanged baseline, including an intermittent scheduler fixture. The host timing probe uses identical executable code on both trees; its initial extra late samples did not recur in an isolated candidate run. [Full accounting and evidence](host-suite.md) distinguish these results from skipped prerequisites and advisory timing checks. This is not a passing full product gate.

## Native fit and candidate packages

| Stock model | Application bytes | Free XIP | Free normal RAM | Margin above the 8,192 B pool reserve |
|---|---:|---:|---:|---:|
| Elite | 552,672 | **0 B** | **536 B** | **688 B** |
| Pro | 552,664 | **8 B** | **536 B** | **688 B** |

Both models link and pass the native flash-map checks. The additional row keys use 72 B; the linked normal-RAM total increases by 56 B after layout and unused-state elimination. There is no extra framebuffer. XDATA remains 8,078/8,192 B and FITTAB remains 4,817/4,864 B. [Elite log](logs/native-elite.log) · [Pro log](logs/native-pro.log) · [Elite map](logs/elite.map.gz) · [Pro map](logs/pro.map.gz)

The files retain version **0.0.31** and its published model-specific loader, bundled controller, fonts, preset and sample regions. Only the application and required checksums change. The composer verifies that the protected flash image matches the exact image run in the emulator; the seeded project and samples outside that region are supplied by the existing replay fixture.

| Model | Candidate | SHA-256 |
|---|---|---|
| Elite | [DnBOX-0.0.31-SMK37-Elite-display.fwsc](packages/DnBOX-0.0.31-SMK37-Elite-display.fwsc) | `d3549d8ed4907e7eedd4d3a3462b14680fd3cf81d12ea61cf0b5bac047e90282` |
| Pro | [DnBOX-0.0.31-SMK37-Pro-display.fwsc](packages/DnBOX-0.0.31-SMK37-Pro-display.fwsc) | `9656ff05919366b60b857204248cf4eedda113ccbde4310b92089dec88d31e90` |

Each file is 857,761 bytes. Package identities, bundled-controller checks, mocked OTA sessions and the split-data loader/resume fixture passed. [Package checks](logs/package-validation.log) · [Split loader checks](logs/split-loader-validation.log) · [Elite preservation receipt](packages/DnBOX-0.0.31-SMK37-Elite-display.json) · [Pro preservation receipt](packages/DnBOX-0.0.31-SMK37-Pro-display.json)

These are branch candidate packages; the live catalog is unchanged and no device was written.

## Build and package reproduction

Use the same JieLi toolchain, SDK and model-matched inputs as the baseline [direct profile](../synth-one-realtime-handoff/guarded-dsp/realtime-playback/direct-playback.md), with the [recorded flags](native-flags.txt), its `direct-settings.json`, `X0X_FITTAB_RODATA=1` and `X0X_FITTAB_IN_APP=1`. The diagnostic driver receives `--profile playback-lcd-elite` or `playback-lcd-pro` and `--nightly-version 0.0.31`.

`compose-package.py` takes the model, pinned published package, native candidate package, the candidate package used to seed emulation, and output path. It verifies model/version, complete container and application CRCs, controller identity, all non-application regions and emulator protected-flash equality. It rejects Python optimized mode so its verification assertions cannot be disabled. The optimized-mode negative test failed before that guard and passes after it; normal outputs retain the hashes above.
