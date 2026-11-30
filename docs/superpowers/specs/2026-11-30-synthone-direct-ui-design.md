# Synth One direct firmware editor

## Intent

Expose every currently supported Synth One sound parameter on physical K5–K8 with readable names, musical values and the project's R22 components. The current implementation exposes 14 of 91 sound fields on panels and hides 77 in nested lists. This change is firmware UI work; DSP parameter domains, preset formats, release numbers and device state are outside its scope.

## Design

Keep the 14 existing sound families and provide a four-control bank for each coherent parameter group. There are 28 sound banks covering all 91 controls exactly once. Include ARPEGGIATOR and SOUND as two more directly reachable families. Arp On/Range/Mode/Speed and Steps/Interval/Gate are directly available; the existing SEQ held-step path retains its 48 fields.

K2 and PARA browse banks and cross family boundaries in both directions (PARA forward), wrapping over the whole editor. SCALE opens a single family chooser focused on the current family. SCALE or right-arrow selects the family and immediately returns to its knob panels. Left-arrow or PATCH cancels the chooser. A chooser is a navigation surface: K3 and K5–K8 must not edit an obscured parameter. K3 part selection and K4 pattern selection retain their ordinary panel roles. Each bass part remembers its family. Navigation must not reload presets, alter patch data, release held notes, or mutate another part.

Materialize only the selected family's one to three banks in the existing page buffer. This preserves MAXPAGES and LIST_MAX. The keyboard stores two family bytes; controller previews save two more so they can restore both parts. Controllers query a stable complete 31-bank table without allocating that table in RAM. Preview translation uses first-page indexes generated from the same catalog. R22 flat panels retain physical knob order, a distinct selected-row marker, existing header context and the ordered 16-step footer. Shorter families use taller panels; no duplicate editable readouts or decorative graphs fill the space. Labels are at least 8 px and values at least 11 px at native 240×240. Units and enum names remain unambiguous. Full-width filter and amplitude ADSRs read the actual engine snapshot. All special rendering resolves semantic factory IDs rather than catalog offsets.

When arpeggiator hooks are disabled, omit that family from the chooser and both browsing directions; the controller table then has 29 banks. The production profile retains all 31 banks.

## Approaches considered

1. A single long parameter list retains the ambiguity and single-knob editing the user rejected.
2. A larger global page table exposes everything but consumes scarce firmware pool RAM.
3. Selected-family panels plus flat cross-family browsing and a one-level jump chooser expose the full catalog with the existing buffers. This is the implementation choice under the user's direction to proceed autonomously using the UI guidelines.

## Constraints and qualification

Use `docs/design/UI-SOURCE-OF-TRUTH.md` and `UI-DEFECT-TESTS-SPEC.md`. Keep stock RAM, POOL_MIN and nonnegative XIP. Do not modify DSP algorithms, release version, workflows, main, public releases or hardware. Start at current nightly source `2743ed2`, preserving its fixes. Use test-first native input scenarios, all-parameter binding checks on both parts, native framebuffer review in both themes, focused UI/arp/preset regressions, and Elite/Pro native builds. Existing failures remain identified separately. Independent review must inspect implementation and representative rendered screens. Physical-device validation is not implied by host results.
