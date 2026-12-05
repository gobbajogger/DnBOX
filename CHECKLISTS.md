# DnBOX finish-line checklists
Rules: current dated owner decisions in [FINAL-GOAL.md](https://github.com/gobbajogger/DnBOX/blob/131d8d8ce66f68201360efe214df4abf940eedaa/FINAL-GOAL.md), active RULES.md header and Remote-specific [execution baseline](docs/design/REMOTE-DAW-EXECUTION-BASELINE.md). November v2 and dated evidence do not revive superseded policy. Each applicable technical check must have exact-head evidence (paired exact SHAs for connected Remote/firmware); NOT_RUN is not PASS. For full/site-only gates, applicable NOT_RUN blocks acceptance. Never weaken a valid current threshold to pass. Document and independently review corrections to checks. Unrelated goals are not redefined by this Remote correction; resolve conflicts against the latest explicit decisions.

Common to every lane (C1–C6)
- C1 Focused checks PASS at the actual PR head (plus Elite and Pro stock builds when firmware changed); record exact SHA and evidence. Documentation-only changes require content, link and policy checks; they do not prove product behavior. Applicable full combined/site-only gates are separate from focused checks and owner authorization.
- C2 Verify current integration ancestry/no-loss at the actual head; for a stacked Remote PR verify its exact parent head and parent integration ancestry. No unexplained deletions. Authorized sync uses merge, not rebase; do not merge merely to satisfy this check while a hold is active.
- C3 Independent non-builder review at the exact reviewed SHA. For Remote, cover affected UI, protocol, state, storage, timing and safety behavior. For documentation changes, review content, links and policy consistency. Numerical visual scores are diagnostic only. Verified defects block acceptance.
- C4 Hard-limit scan clean: no Secrets, no `.github/workflows`, no SuperJ6 installer, no PSRAM, no file ≥ 50 MB outside LFS (gate step `limits`).
- C5 `docs/lanes/<lane>.md` records each applicable check as PASS with evidence or OPEN/FAIL/NOT_RUN with reason and next action. Historical PASS is scoped to its exact source and cannot be inherited. Completion requires all applicable evidence and owner acceptance.
- C6 Record technical readiness separately from the owner authorization and integration state. Only after the owner explicitly lifts the respective draft hold and authorizes integration may `integ` mark ready or merge into the designated integration branch. Passing checks alone is never permission. #1040/#217 and #215/#216/#1037/#1039 stay Draft; no agent push/merge to main, publication or device write.

## sound — Synth One, SuperJ6, Chicago, Miami, presets, A/B
- S1 Synth One renderer rebuilt from 56079bbd; host renders all factory programs with 0 NaN/Inf and 0 xruns in the host test.
- S2 Synth One A/B bench vs the original: per-program spectral/level difference report committed; every program within the bench thresholds written in the report header before the run.
- S3 SuperJ6: all 64 controls bound, FX routing and preset binding done; host test proves each control changes the output.
- S4 SuperJ6 A/B bench vs the originals (uses the 14/56 comparison ZIP); report committed, within its pre-declared thresholds.
- S5 AudioKit-faithful presets: all 640 presets / 12 banks mapped with verified parameter mapping (test checks every preset loads and maps every parameter).
- S6 Memory: Elite and Pro link with every engine in, stock memory, no PSRAM; pool margin ≥ 512 B above the 8192 B floor; measured per-engine RAM/flash report committed (`docs/lanes/sound-memory.md`).
- S7 Retired slot-2 engine: the gate `retired-engine` step returns 0 mentions in the whole repo outside history/changelog and the upstream AudioKit Synth One banks (assets/factory_banks/synthone/*.json).

## fwui — every firmware screen in R22
- F1 Every firmware screen uses R22 components (909/808 pattern) and the shared glyph library; screen inventory in `docs/lanes/fwui.md` with a 240x240 render per screen committed.
- F2 Geometry detector: 0 findings on every screen domain (today 107 on the drum slice) at one SHA.
- F3 Code space: Elite and Pro link within stock flash (XIP free ≥ 0 B); link map committed.
- F4 Pan L50..C..R50 on every pan readout (test); battery R22 4-level icon in every top bar (test).
- F5 Pads/LEDs drive the sequencer on 909/808/BREAK param pages (host test); hold-GLOBE clear/copy passes the full host suite.
- F6 Firmware slider lane: thin per-step velocity/chance/pitch/pan sliders, switched by tapping the lane label (host scenario test + render).
- F7 SuperJ6 and Synth One pages exist with label + glyph + value-with-unit controls; no explanatory text on any screen (text scan test).

## integ — consolidation, combined firmware, cleanup
- I0 Check both actual integration heads with applicable current Local gates. Record baseline failures at exact SHAs; no new regressions. Prior reports of 43 missing visual baselines and a qualified-catalog output-dir issue are dated evidence, not current counts. Recheck; no indiscriminate golden generation, and review state-specific references before acceptance.
- I1 `integration/dnbox-consolidated` + `CONSOLIDATED-STATE.md` in both repos, listing every merged branch/PR with SHAs.
- I2 Combined Elite/Pro firmware (PR #869 work) builds from the consolidated branch with all applicable lanes merged; full host suite 0 FAIL / 0 NOT_RUN. Prior 426 ok / 28 FAIL was a dated receipt, not a current result.
- I3 The blanket 10-minute heavy-playback host measurement was dropped by the user 2026-11-23 23:36 VLAT; applicable audio-stress and scoped realtime/dropout/load/guard checks remain. Chicago coefficient cache and Miami options kept (R013/R014).
- I4 compact-programs run clean under LeakSanitizer (run outside a tracer), log at SHA.
- I5 BREAK: the User's 5 samples embedded, preview before choosing works, `/private-audio/` 404 on Pages fixed.
- I6 Roadmap files (Complete/Working/Pending, PR #887) match the consolidated SHA; #120 voting works at runtime (test).
- I7 Cleanup batch (after all lanes merge): every stale branch tagged `archive/<branch>` then deleted, stale PRs closed with a link, protected branches and archive/backup/handoff refs untouched; authorized cleanup only, before/after counts and reachability proof committed; repos renamed `DnBOX` / `DnBOX-nightly`, links/Pages/README/remotes updated, old URLs redirect.

## remote — FunkyBeats port, connected browser Remote
- R1 Every Remote page/state follows the selected December 3 desktop A/touch B reference and latest owner-approved source-pinned firmware UI. Verify real glyph/label/unit/domain/state parity; keep all applicable eight historical correction-note regressions. The old Remote draft PDF was disowned as a target; old PDF/header SSIM is diagnostic only. Missing new baselines are open, not PASS.
- R2 FunkyBeats ported (roll, step sequencer, mixer, clip launcher, synth editor), restyled R22, MIT notice in `LICENSES/` and file headers.
- R3 No tool modes: no Select/Draw/Erase row; gesture tests for create, move, resize, delete, zoom, pan on the roll.
- R4 Thin per-step slider lane (velocity, chance, pitch, pan) under roll and drums, switched by tapping the lane label; no selected-note panel (tests).
- R5 All pages usable at desktop, phone portrait and landscape (including 390x844 and 844x390), and tablet; one model across auto/manual presentation and orientation; no clipped/unreachable controls. Actual touch and keyboard tests; 40 CSS px minimum, aim 44 where practical.
- R6 Bidirectional browser Remote control bound to real negotiated firmware; device readback/observations, session retirement, conflict handling and external clock. Distinguish host, native runtime and physical USB/BLE evidence. Responsive mockups and declared codec capability do not establish device support. TouchOSC remains deferred per FINAL-GOAL.md (2026-11-23) unless explicitly reauthorized by the owner; it is not a Remote acceptance gate.
- R7 [Nightly structural browser fixtures](https://github.com/gobbajogger/DnBOX-nightly/blob/b9d8621316d3cc5d2562f1d6e65d5499826d1a56/tests/visual/fixtures/web-structural/browser_fixtures.py) PASS with normal-sandbox Chromium at the actual Remote PR head; firmware-only source checkout is not the browser test environment.
- R8 Session/Arrangement: approved A/B share one model and device authority; independent per-track pending launch, scene No change/Stop, supported quantization, immediate global transport Stop, capture at device time and explicit return to Arrangement; preserve unaffected material and project/history on layout switch. Keep pending request identity and apply acknowledgement once. Test actual acknowledgements and both presentations.
- R9 Motion: source-backed continuous, discrete, curved and relative envelopes, track/clip scope, independent loops, live recording, override/restore, unset vs zero and bounded native storage. Verify actual playback, ownership, readback, migration and timing; unsupported capabilities are not live.
- R10 Complete delivery: all-page glyph/control parity and prior requirements crosswalk, exact-head focused and independent review, actual phone/tablet connectivity and Elite/Pro qualification at compatible paired SHAs; real implementation previews with simulation/host/device evidence distinguished. Owner-run physical writes/qualification are separate; NOT_RUN remains open. Draft and release holds remain until explicitly lifted.

## web — website, installer, emulator, nightly page
- W1 All 19 routes + redirects build and pass `npm test`; the 2 firmware-link test failures fixed.
- W2 Installer, emulator, import/export work (existing tests + browser tests PASS).
- W3 1:1 HTML firmware UI matches fwui's 240x240 renders at the same SHA (pixel/structure diff test).
- W4 Pages explain what musicians can do, no technical explainers (content test); every page usable in phone landscape.
- W5 Nightly page published only if separately authorized by the owner after applicable site-only/full technical gate; verify the live URL returns the built bytes (hash check). The current Remote documentation correction is not publication authorization.
