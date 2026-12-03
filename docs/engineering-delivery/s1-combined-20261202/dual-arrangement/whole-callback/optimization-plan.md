# Whole Audio Callback Optimization Implementation Plan

> **For agentic workers:** Use Superpowers subagent-driven development or executing plans; use the failing test and exact reference before changes.

**Goal:** Reclaim actual audio callback time on both models, regardless of which normal engine/preset occupies each lane, without moving overruns to other presets, transitions, tails or idle.

**Architecture:** Apply independent observers to the same pinned image to identify what remains on the critical path. Remove shared work (CPU cycles, buffer traffic, or duplicate ordering work) rather than forcing a route for selected patches. Admit a change only after matched baseline and candidate runs across scenario classes.

**Tech stack:** DnBOX JieLi firmware, SMK-37 Elite/Pro native images, strict 360 MHz emulator replay, independent direct-DMA witness, host PCM/state comparisons, Python matrix audit.

**Spec:** Draft #1038, underlying 178-case release matrix at 98154ccf9b9df9d89c0d91e9bde7f5fa416238f8; failed-window evidence at 770ed2c9223aa9a3233565130fc4ed4045752823.

## Global constraints

No preset-specific production routes, threshold changes, quality reductions, PSRAM, additional latency, or changes to accepted UI/input behavior. Keep flash/RAM/lease reserves, physical device writes forbidden, no production/publish/merge. Clean qualifying cases require whole PCM/event equivalence to reference, zero guard, zero firmware XRUNs, zero failed independent DMA edges, peak at most 10.809 ms.

## Execution

- [x] Establish mixed factory-preset counterexamples and lane asymmetry with exact native load, independent DMA, and unchanged original controls.
- [x] Reproduce the failed-window attribution from independently matched PCM, DMA, flash and RAM. For Pro reversed #460/#655, 27/120 admitted callbacks have B publication already late and 91/120 publish B before the flip. Existing 808/B wait explanation does not account for these misses.
- [ ] Instrument exact common final stages: time when FX chunk becomes ready, main master/convert begins and returns, actual first/last active-bank writes and final publication. Keep actuator/source/event order unchanged; require the observer reproduces production outputs byte-for-byte with and without tracing. Attribute tail time, not just callback close.
- [ ] Independently measure shared front-of-path work and common final loop/traffic. Require a direct removable cost large enough to change the critical path (target at least 0.3 ms estimate before engineering a candidate; multiple independent wins may compose). A lower peak alone is not proof if masking, guard, or refill failure changes the executed work.
- [ ] Prove host exactness per stage including FX tails, signed zeros/rounding, clipping, silence, clipping-meter/UI scope behavior, transport, live control, and route fallback; then verify the actual linked layout and reserve.
- [ ] Compare against the same exact baseline fixture on both models. Include true 12-voice unlike wet/reversed arrangements, hard six-voice and idle controls, active authored ARP/SEQ, long tails plus retriggers, and supported mixed non-S1 cases. Require unchanged provenance, real load and acceptable audio evidence per scenario; never average away one preset or board regressing. Handle threshold-adjacent measurements with repeated trials, not by changing the gate.
- [ ] Promote only broadly non-regressing candidates to the full 178-case release gate plus newly measured costly paths. Diagnostic traces, failing audio prefix matches, and small wins remain draft evidence only. Mark release status only once all gates pass.
