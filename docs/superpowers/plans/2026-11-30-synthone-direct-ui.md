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

- [ ] Write a real-input regression expecting SCALE/section selection to close the list and expose K5–K8; verify it fails on the baseline.
- [ ] Add named banks to the catalog, a bounded family page emitter, per-part family state and flat K2/PARA cross-family navigation.
- [ ] Replace nested editing with a direct section jump. Preserve SOUND admission and all arp/step controls; suppress obscured edits.
- [ ] Verify all 91 expected IDs exactly once per owner, correct knob readback, preset/peer isolation, navigation continuity and chooser cancel.
- [ ] Commit the behavior and passing focused checks.

## Task 2: Native visual components

Files: `firmware/src/app/ui.c`, focused framebuffer checks and native render evidence.

- [ ] Reproduce the missing full-width ADSR and catalog-offset alias defects with semantic assertions.
- [ ] Resolve Synth One render roles by factory IDs, shorten panel-context labels, use readable units/enums and value-driven semantic glyphs.
- [ ] Fit one to three banks into the existing 240×240 panel area with shared R22 style and preserved footer.
- [ ] Capture and inspect all sections in both themes and relevant extrema; verify graph/control ownership and text bounds.
- [ ] Commit verified visuals and evidence.

## Task 3: Build, independent review and checkpoint

- [ ] Run the affected host regression set; record pre-existing failures separately.
- [ ] Build Elite and Pro with the exact current native profile; inspect flash and pool margins.
- [ ] Obtain independent code and native-image review, fix material findings and rerun affected checks.
- [ ] Update the firmware lane record with commands, results, exact baseline and limitations; commit and push the dedicated branch.
