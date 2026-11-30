# Playback display lag implementation plan

> **For agentic workers:** Use Superpowers systematic debugging, test-driven development, executing-plans and verification-before-completion. The primary agent owns production code; the display worker owns the regression fixture. Independent review follows verification.

**Goal:** Reduce screen lag during playback without changing visible pixels, input semantics, audio scheduling or the current firmware version.

**Architecture:** The six-row raster currently rebuilds and hashes every pixel before discovering that a panel is unchanged. Cache a fingerprint of the recorded drawing commands for each 16-row tile band, then keep the existing pixel hashes and bounded DMA for bands whose commands changed. Deterministically initialize record padding and include rendering context in the fingerprint.

**Tech stack:** C, existing whole-app host fixture, JieLi Elite/Pro native builds, strict fm1-live emulator.

**Spec:** User request of 30 November 2026: “Need to fix screen lag at playback.” Source is the published 0.0.31 build, `2743ed2dd109fb4ae555466b6134ef437923bef7`. This plan records the bounded implementation of that request.

## Global constraints

- Keep the current fonts, Synth One bindings, screen appearance and 0.0.31 identity.
- Keep audio DSP, IRQ priorities, SPI clock, input servicing, PSRAM policy and pool reserve unchanged.
- No physical device writes, history rewrites, main updates or workflow changes.
- Native XIP free must remain nonnegative; qualify RAM on both models.
- Report host and emulator evidence separately from physical-device behavior.

## Review focus

- An unchanged record stream with a different background, theme or font fallback must redraw.
- Page changes and explicit invalidation must repaint even if commands match an earlier page.
- A popup and the ordinary controls share tile storage; switching owners must not skip repaint.
- A DMA/input callback may invalidate the remaining frame; its invalidation must survive.
- Variable-length text padding must not depend on stale DMA bytes.

## Task 1: Avoid raster work for unchanged drawing commands

**Files:** `firmware/src/canvas_tape.h`, `firmware/src/app/canvas_tape_replay.h`, `firmware/src/app/ui.c`; regression in `tests/host/ui_playback_raster_test.c` and `.sh`, registered in `tests/run_tests.sh`.

**Interfaces:** Existing drawing, UI and LCD interfaces remain unchanged. The thin-raster tile arrays reserve one command fingerprint beside each row of 15 pixel fingerprints. Non-thin rendering keeps its existing layout.

- [ ] Write and run the real-UI regression against the published source. Expect failure because unchanged scenes still replay raster slices.
- [ ] Hash only records intersecting the tile band, including immutable replay context. Keep the existing dirty pixel check and emit behavior.
- [ ] Run the regression through unchanged scenes, playback, mutations, forced refresh, themes, font state and popup restoration. Expect zero stale pixels and bounded transfer sizes.
- [ ] Run existing bounded LCD and affected UI tests. Compare before/after framebuffers and record fresh output.
- [ ] Build both models using the reproduced Nightly settings, inspect flash/pool/RAM. If the added command cache does not fit, first reduce duplicated hash work in this same rendering path; do not remove product features or reduce reserves.

## Task 2: Measure, independently review and checkpoint

**Files:** Evidence under `docs/engineering-delivery/playback-screen-lag/`; source remains owned by Task 1.

**Interfaces:** Task 1 produces a host-tested candidate and Elite/Pro linked packages; this task compares them to identical baseline inputs.

- [ ] Compare strict-emulator frame cadence and audio counters using the same package inputs, project, keys, timing model and duration as baseline. Expected: faster screen refresh with no increased audio misses. Record limits of each model.
- [ ] Run the project test command once, classify any failures against the unchanged base, and resolve introduced failures.
- [ ] Obtain independent whole-diff review; fix material findings with regression evidence.
- [ ] Commit source, tests and concise measurements to the isolated firmware branch and push a durable checkpoint. Link exact code and available candidate builds; make no unmeasured device claim.
