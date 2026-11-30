# Synth One Direct UI Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans for implementation; independent audit and review agents support this session.

**Goal:** Expose all 91 supported sound controls on explicit K5–K8 panels, with flat browsing and a one-level family jump.

**Architecture:** A single compact catalog defines family, bank and control records. The page builder materializes one family in existing buffers. Native editing and DSP/persistence bindings remain authoritative.

**Tech Stack:** Embedded C, existing R22 canvas/glyphs, native host fixtures, JieLi Elite/Pro builds.

**Spec:** `docs/superpowers/specs/2026-11-30-synthone-direct-ui-design.md`

## Global Constraints

- Keep stock RAM, POOL_MIN and nonnegative XIP.
- Do not modify DSP algorithms, release version, workflows, main, public releases or hardware.
- Labels are at least 8 px and values at least 11 px at native 240×240.
- Preserve independent A/B owners, preset identity, held notes and the 16-step footer during navigation.

## Review Focus

- Complete forward/backward traversal, including boundaries and return from the family chooser.
- Stale page/engine changes and independent A/B family selection.
- Obscured knob edits while the family chooser is open.
- Long labels, numeric extrema, enum values and both themes at 240×240.
- Envelope semantic identity, applied values and native build memory fit.

## Task 1: Direct catalog, navigation and input ownership

Files: `firmware/src/app/ui_synthone_controls.h`, `firmware/src/app/ui.c`, `tests/host/preset_navigation_noop_test.c`, new direct UI test fixture/runner.

- [x] Write a real-input regression expecting SCALE/section selection to close the list and expose K5–K8; verify it fails on the baseline.
- [x] Add named banks to the catalog, a bounded family page emitter, per-part family state and flat K2/PARA cross-family navigation.
- [x] Replace nested editing with a direct section jump. Preserve SOUND admission and all arp/step controls; suppress obscured edits.
- [x] Verify all 91 expected IDs exactly once per owner, correct knob readback, preset/peer isolation, navigation continuity and chooser cancel.
- [x] Commit the behavior and passing focused checks.

## Task 2: Native visual components

Files: `firmware/src/app/ui.c`, focused framebuffer checks and native render evidence.

- [x] Reproduce the missing full-width ADSR and catalog-offset alias defects with semantic assertions.
- [x] Resolve Synth One render roles by factory IDs, shorten panel-context labels, use readable units/enums and value-driven semantic glyphs.
- [x] Fit one to three banks into the existing 240×240 panel area with shared R22 style and preserved footer.
- [x] Capture and inspect all sections in both themes and relevant extrema; verify graph/control ownership and text bounds.
- [x] Commit verified visuals and evidence.

## Task 3: Build, independent review and checkpoint

- [x] Run the affected host regression set; record pre-existing failures separately.
- [x] Build Elite and Pro with the exact current native profile; inspect flash and pool margins.
- [x] Obtain independent code and native-image review, fix material findings and rerun affected checks.
- [x] Update the firmware lane record with commands, results, exact baseline and limitations; commit and push the dedicated branch.

## Completion record

Behavior, visual components, memory-fit cleanup and controller corrections were committed together as `56f8aed338db2f188e57433c38526a532a471a36`. Both exact native builds used a clean checkout of that commit. The complete control map, 66 native frames, independent review outcome, sanitized logs, source hashes and build receipts are in `docs/lanes/fwui/current/synthone-direct/`. This is a reviewed branch checkpoint, not a device flash or public release.
