# Host suite inventory — 2026-11-30

**Ordinary default result: 496 passed, 63 failed, 2 optional tests not run; exit status 1.** Every failure is listed below with its evidence. No unrelated test, production, dependency, or fixture repair was made.

## Invocation and source scope

`sh tests/run_tests.sh` ran with unchanged project defaults and no selection or environment overrides, from 20:19:57 to 20:44:29 VLAT (24 min 32 sec; the machine receipts retain UTC). The runner used its default eight host jobs and serial install/mock-device/scenario phases. [Invocation and before/after hashes](invocation.json), [complete runner output](suite.log), and [result](result.json) are preserved.

This ordinary run spans a source update and is a diagnostic inventory. It does not certify one exact final revision. The start `s1c.c` SHA-256 was `b06734013033430a510a6a39a35a669fc95d24da94c67d46bd5e7fd39cdc3b5e` (cold fix, subsequently committed as `2a8b76b740521e9a37a37f8beac4984f658d5a40`). All seven registered S1 tests completed before the later subnormal-tail extension. The recorded end SHA was `3a034731b13f62144ce36bc76c8a526e2e20eaa3f7e5f9e4460f4cc710624d41`; the silent-advance test source also changed later. The runner script hash remained identical during the run. Final extension validation is the separately run focused-eight set owned by the root task.

The baseline is `2743ed2dd109fb4ae555466b6134ef437923bef7`, materialized with `git archive` into a private validation directory. Narrow baseline reruns used the original test scripts/defaults where practical; the caption mutation failure was reproduced by its exact failing assertion, and the web format failures by the web test directly. [Reproduction commands and exits](baseline-reproductions.json) document those scopes. A [byte comparison of 2,267 existing files](source-comparison.json) found only the cold S1 implementation, its silent-advance fixture, and runner registration changed. No existing failing test source or its unrelated production implementation changed.

## Focused Synth One checks at the cold checkpoint

All seven requested names passed after the signed-zero guard correction, and all seven also passed within the ordinary invocation. The earlier intermediate matrix mismatch was resolved by that correction and the final matrix rerun.

| Test | Result | Evidence |
| --- | --- | --- |
| `s1c-programs` | PASS | [log](cold-focused/s1c-programs.log) |
| `s1c-delay-wrap` | PASS | [log](cold-focused/s1c-delay-wrap.log) |
| `s1c-delay-live` | PASS | [log](cold-focused/s1c-delay-live.log) |
| `s1c-silent-advance` | PASS | [log](cold-focused/s1c-silent-advance.log) |
| `s1c-idle-matrix` | PASS | [log](cold-focused/s1c-idle-matrix.log) |
| `s1c-idle-engine` | PASS | [log](cold-focused/s1c-idle-engine.log) |
| `s1c-fx-controls` | PASS | [log](cold-focused/s1c-fx-controls.log) |

The default factory matrix covered 694 programs plus INIT and 512 directed signed-zero/control-boundary cases: 695 audible wakes, zero idle admission misses, and exact on/off state, buffer, and output comparison. Its trace SHA-256 was `f5b852dd4fc572a0bd823cd3f6a1ffdd31f2c375a4eefbd6bc74dfb70619f8ab`.

The whole-engine integration used both production bass owners, queued wake, held notes, sustain/release, audible effects after voice release, and exact arpeggiator event frames/restart. With the actual shipping DSP profile it produced 11,399,802 identical trace bytes (SHA-256 `2b0ae5c3f9cface696d376d65d64177e3056398a8ea86580bb72842b372a4fc2`). [Profile and explicitly omitted native-only flags](cold-focused/engine/profile.json) and compiler commands are preserved. CPU2 execution is synchronous in this host fixture; it supplies functional evidence, not native timing or multicore scheduling evidence.

## Failure categories

| Category | Count | Basis |
| --- | ---: | --- |
| Baseline fixture/assertion failures | 29 | Same failures reproduced from the pinned baseline; the caption case uses the exact failing source assertion. |
| Baseline host timing gate | 1 | Both default runs exceed the dry-Synth-One timing threshold; changed compact S1C is absent from the actual binary. |
| LeakSanitizer runtime | 21 | Logs contain the fatal ptrace diagnostic, including nested or captured stderr where necessary. |
| Historical comparison inputs | 6 | Required old ref/object paths are absent; no substitute reference was used. |
| Missing runtime/install dependencies | 6 | Missing NumPy installation fixture, Playwright Chromium executable, or Lua 5.1. |

### Timing and sanitizer limits

The ordinary `render-timing` test reported three blocks above 3,869.7 µs and a Synth One/rest ratio of 0.152 against a 0.134 limit. The exact baseline rerun reported two late blocks and a ratio of 0.138 against the same limit. Both failed. [Actual binary source closure and symbol evidence](timing/source-closure.json) confirms `s1_dry_part.c`/`s1_dry_voice.c`, with `X0X_S1C=0` and no changed `s1c.c` linked. These host measurements do not establish an AC79 performance result.

LeakSanitizer cannot execute under this traced runtime. The original 21 results remain FAIL. Limited diagnostics with `ASAN_OPTIONS=detect_leaks=0` passed for all four composed-MIDI targets, BLE replay, and the 694-program pack reader; ASan and UBSan remained enabled, while LeakSanitizer was explicitly NOT_RUN. [MIDI diagnostic receipts](diagnostics/composed-midi-epoch/results.json) and [baseline capture/pack receipts](diagnostics/results.json) distinguish these follow-ups from unchanged-default results.

### Every failed test

| Test | Attribution | Observed reason | Evidence |
| --- | --- | --- | --- |
| `panic-clear` | LeakSanitizer runtime | Fatal LeakSanitizer ptrace diagnostic at shutdown. | [default log](failures/panic-clear.log) |
| `project-rates-companion` | Baseline fixture | Eight web format assertions disagree with the baseline format/adoption rules; all 18 generated firmware transfer cases passed. | [default log](failures/project-rates-companion.log); [baseline](baseline/project-rates-companion-web.log) |
| `composed-midi-epoch` | LeakSanitizer runtime | Fatal LeakSanitizer ptrace diagnostic at shutdown. | [default log](failures/composed-midi-epoch.log); [detail 1](supplemental/host/composed-midi-epoch/native-raw/asan-ubsan.run.log); [detail 2](supplemental/host/composed-midi-epoch/native-scheduled/asan-ubsan.run.log); [detail 3](supplemental/host/composed-midi-epoch/host/asan-ubsan.run.log); [detail 4](supplemental/host/composed-midi-epoch/loader/asan-ubsan.run.log) |
| `original-release-integration` | Baseline fixture | Stop assertion expects physical owners to be cleared; baseline retains non-sequence owners (line 283). | [default log](failures/original-release-integration.log); [baseline](baseline/original-release-integration-normal.log); [detail 1](supplemental/ui-theme/original-integration/normal.log) |
| `chicago-fx2-inserts` | LeakSanitizer runtime | Fatal LeakSanitizer ptrace diagnostic at shutdown. | [default log](failures/chicago-fx2-inserts.log) |
| `original-sound-cell` | LeakSanitizer runtime | Fatal LeakSanitizer ptrace diagnostic at shutdown. | [default log](failures/original-sound-cell.log) |
| `original-release-ui` | LeakSanitizer runtime | Fatal LeakSanitizer ptrace diagnostic at shutdown. | [default log](failures/original-release-ui.log); [detail 1](supplemental/ui-theme/original-ui/sanitized.log) |
| `original-build` | Baseline fixture | Three assertions expect older Chicago and -Os compiler flags; baseline build.py emits different shipping flags. | [default log](failures/original-build.log); [baseline](baseline/original-build.log) |
| `state-trace-diagnostic` | Baseline fixture | The source extractor includes unrelated render helpers in its isolated fixture; first undefined symbol is FM1_DELAY_CODE. | [default log](failures/state-trace-diagnostic.log); [baseline](baseline/state-trace-diagnostic.log) |
| `sound-reset` | LeakSanitizer runtime | Fatal LeakSanitizer ptrace diagnostic at shutdown. | [default log](failures/sound-reset.log) |
| `panic-notes` | LeakSanitizer runtime | Fatal LeakSanitizer ptrace diagnostic at shutdown. | [default log](failures/panic-notes.log) |
| `drum-fill` | LeakSanitizer runtime | Fatal LeakSanitizer ptrace diagnostic at shutdown. | [default log](failures/drum-fill.log) |
| `cq-reclaim` | LeakSanitizer runtime | Fatal LeakSanitizer ptrace diagnostic at shutdown. | [default log](failures/cq-reclaim.log) |
| `optimization-equivalence` | LeakSanitizer runtime | Fatal LeakSanitizer ptrace diagnostic at shutdown. | [default log](failures/optimization-equivalence.log) |
| `storage-warning` | Baseline fixture | Reset returns busy while boot parameter work remains queued; fixture expects ui_project_reset()==0. | [default log](failures/storage-warning.log); [baseline](baseline/storage-warning.log) |
| `ui-theme` | LeakSanitizer runtime | Fatal LeakSanitizer ptrace diagnostic at shutdown. | [default log](failures/ui-theme.log); [detail 1](supplemental/ui-theme/theme/sanitized.log) |
| `pattern-preset-notelock` | LeakSanitizer runtime | Fatal LeakSanitizer ptrace diagnostic at shutdown. | [default log](failures/pattern-preset-notelock.log) |
| `project-runtime` | Baseline fixture | Reset rejects queued manual note/drum work; fixture expects ui_project_reset()==0 at line 102. | [default log](failures/project-runtime.log); [baseline](baseline/project-runtime.log) |
| `engine-808-scratch-alias` | Historical input | Required historical comparison object/ref or source path is unavailable in the provided repository; no alternate baseline was substituted. | [default log](failures/engine-808-scratch-alias.log) |
| `smc-boot-saved-roles` | Baseline fixture | Source extractor expects an older load_sound call sequence and raises ValueError before compilation. | [default log](failures/smc-boot-saved-roles.log); [baseline](baseline/smc-boot-saved-roles.log) |
| `ble-midi-receive` | LeakSanitizer runtime | Fatal LeakSanitizer ptrace diagnostic at shutdown. | [default log](failures/ble-midi-receive.log) |
| `ble-capture-replay` | LeakSanitizer runtime | Fatal LeakSanitizer ptrace diagnostic at shutdown. | [default log](failures/ble-capture-replay.log); [detail 1](diagnostics/ble-capture-replay-default-revealed-stderr.log) |
| `ble-device-setting-flow` | Baseline fixture | Source extractor returns None for a requested project helper before compilation. | [default log](failures/ble-device-setting-flow.log); [baseline](baseline/ble-device-setting-flow.log) |
| `ble-toggle-persistence-gate` | LeakSanitizer runtime | Fatal LeakSanitizer ptrace diagnostic at shutdown. | [default log](failures/ble-toggle-persistence-gate.log) |
| `drum909-tune-pitch` | Historical input | Required historical comparison object/ref or source path is unavailable in the provided repository; no alternate baseline was substituted. | [default log](failures/drum909-tune-pitch.log) |
| `part-order` | Baseline fixture | Fixture calls key_event with two arguments; baseline now requires three. | [default log](failures/part-order.log); [baseline](baseline/part-order.log) |
| `synthone-pack` | LeakSanitizer runtime | Fatal LeakSanitizer ptrace diagnostic at shutdown. | [default log](failures/synthone-pack.log); [detail 1](diagnostics/synthone-pack-default-revealed-stderr.log) |
| `ui-selected-adsr-readout` | Baseline fixture | Ten Synth One RGB565 golden-frame mismatches; baseline produced exactly the same actual and expected hashes. | [default log](failures/ui-selected-adsr-readout.log); [baseline](baseline/ui-selected-adsr-readout.log) |
| `ui-envelope-graph` | Baseline fixture | Two Synth One ADSR rows fail the fixture graph assertion; same on baseline. | [default log](failures/ui-envelope-graph.log); [baseline](baseline/ui-envelope-graph.log) |
| `adaptive-break-controls` | Baseline fixture | Fixture calls key_event with two arguments; baseline now requires three. | [default log](failures/adaptive-break-controls.log); [baseline](baseline/adaptive-break-controls.log) |
| `break-held-edit-journey` | Baseline fixture | Fixture calls key_event with two arguments; baseline now requires three. | [default log](failures/break-held-edit-journey.log); [baseline](baseline/break-held-edit-journey.log) |
| `engine-brk-mute` | Baseline fixture | Strict production-function source extraction raises ValueError before compilation. | [default log](failures/engine-brk-mute.log); [baseline](baseline/engine-brk-mute.log) |
| `gate-trap` | Dependency | Validation-input hashing cannot open an absent NumPy installation fixture (_core/tests/_locales.py); test does not reach its intended validation flow. | [default log](failures/gate-trap.log) |
| `validation-inputs` | Dependency | Validation-input hashing cannot open an absent NumPy installation fixture (_core/tests/_locales.py); test does not reach its intended validation flow. | [default log](failures/validation-inputs.log); [baseline](baseline/validation-inputs.log) |
| `dev-validate` | Dependency | Validation-input hashing cannot open an absent NumPy installation fixture (_core/tests/_locales.py); test does not reach its intended validation flow. | [default log](failures/dev-validate.log) |
| `dev-validate-composed` | Dependency | Validation-input hashing cannot open an absent NumPy installation fixture (_core/tests/_locales.py); test does not reach its intended validation flow. | [default log](failures/dev-validate-composed.log) |
| `smk-apc40` | Baseline fixture | Static LCD renderer assertion expects an older smk_clip_lcd565(v) statement. | [default log](failures/smk-apc40.log); [baseline](baseline/smk-apc40.log) |
| `smk-clip-idle` | Baseline fixture | LCD color arithmetic cases pass; static draw-statement assertion fails on baseline. | [default log](failures/smk-clip-idle.log); [baseline](baseline/smk-clip-idle.log) |
| `ui-source-extraction` | Baseline fixture | Extractor fixtures still request the two-argument key_event signature; two baseline errors. | [default log](failures/ui-source-extraction.log); [baseline](baseline/ui-source-extraction.log) |
| `ble-role-switch` | LeakSanitizer runtime | Fatal LeakSanitizer ptrace diagnostic at shutdown. | [default log](failures/ble-role-switch.log) |
| `smk-pad-inputs` | Baseline fixture | Source extractor cannot match the baseline ed_b declaration. | [default log](failures/smk-pad-inputs.log); [baseline](baseline/smk-pad-inputs.log) |
| `project-adoption-identities` | Baseline fixture | Legacy-adoption assertion disagrees with the baseline rule rejecting legacy adoption. | [default log](failures/project-adoption-identities.log); [baseline](baseline/project-adoption-identities.log) |
| `offline-sequencer-browser` | Dependency | The Playwright Chromium headless-shell executable required by this installed Playwright version is absent. | [default log](failures/offline-sequencer-browser.log) |
| `offline-touchosc-lua` | Dependency | Lua 5.1 executable is unavailable. | [default log](failures/offline-touchosc-lua.log) |
| `projects-web` | Baseline fixture | Same eight historical-format/adoption assertions reproduced by the baseline web/test_projects.mjs run. | [default log](failures/projects-web.log); [baseline](baseline/project-rates-companion-web.log) |
| `installer-restore-status` | Baseline fixture | All 15 extracted installer fixtures raise NameError for package_split_bank; reproduced on baseline. | [default log](failures/installer-restore-status.log); [baseline](baseline/installer-restore-status.log) |
| `rec-endpoint-lifecycle` | Baseline fixture | Eight cancelled/external-gate lifecycle assertions fail in the 582,388-check fixture, reproduced on baseline. | [default log](failures/rec-endpoint-lifecycle.log); [baseline](baseline/rec-endpoint-lifecycle.log) |
| `rec-endpoint-storage` | Baseline fixture | Fixture calls save_stream without its required format argument. | [default log](failures/rec-endpoint-storage.log); [baseline](baseline/rec-endpoint-storage.log) |
| `rec-live-smk` | Baseline fixture | Two held-note release assertions fail at lines 213 and 237; reproduced on baseline. | [default log](failures/rec-live-smk.log); [baseline](baseline/rec-live-smk.log) |
| `home-overview` | Baseline fixture | Fixture calls key_event with two arguments; baseline now requires three. | [default log](failures/home-overview.log); [baseline](baseline/home-overview.log) |
| `chicago-span-hold` | LeakSanitizer runtime | Fatal LeakSanitizer ptrace diagnostic at shutdown. | [default log](failures/chicago-span-hold.log) |
| `fma-exact-identity` | LeakSanitizer runtime | Fatal LeakSanitizer ptrace diagnostic at shutdown. | [default log](failures/fma-exact-identity.log) |
| `fxbus-coef-cache` | Historical input | Required historical comparison object/ref or source path is unavailable in the provided repository; no alternate baseline was substituted. | [default log](failures/fxbus-coef-cache.log) |
| `reverb-bank-mapping` | Baseline fixture | Positive mapping test passes, but the low-cut-skipped mutant survives on baseline too. | [default log](failures/reverb-bank-mapping.log); [baseline](baseline/reverb-bank-mapping.log) |
| `chicago-peaking-coef-cache` | Historical input | Required historical comparison object/ref or source path is unavailable in the provided repository; no alternate baseline was substituted. | [default log](failures/chicago-peaking-coef-cache.log) |
| `chicago-ens-hoist` | Historical input | Required historical comparison object/ref or source path is unavailable in the provided repository; no alternate baseline was substituted. | [default log](failures/chicago-ens-hoist.log) |
| `chicago-modulation-hoist` | Historical input | Required historical comparison object/ref or source path is unavailable in the provided repository; no alternate baseline was substituted. | [default log](failures/chicago-modulation-hoist.log) |
| `render-timing` | Baseline host timing | Dry-backend timing limits fail in both candidate and baseline; see measured values above. | [default log](failures/render-timing.log); [baseline](baseline/render-timing.log) |
| `chicago-readout` | Baseline fixture | Status/readout string assertion fails at fixture line 23, reproduced on baseline. | [default log](failures/chicago-readout.log); [baseline](baseline/chicago-readout.log) |
| `ui-synthone-frames` | Baseline fixture | Envelope row assertion fails at fixture line 180, reproduced on baseline. | [default log](failures/ui-synthone-frames.log); [baseline](baseline/ui-synthone-frames.log) |
| `smc-caption-geometry` | Baseline fixture | Positive geometry fixture passes; mutant setup requires one pattern-sound template occurrence, but baseline contains two. | [default log](failures/smc-caption-geometry.log); [baseline](baseline/smc-caption-geometry-assertion.log) |
| `sound-input-hotfix` | LeakSanitizer runtime | Fatal LeakSanitizer ptrace diagnostic at shutdown. | [default log](failures/sound-input-hotfix.log) |
| `bass-automation-switch` | LeakSanitizer runtime | Fatal LeakSanitizer ptrace diagnostic at shutdown. | [default log](failures/bass-automation-switch.log) |

## Not-run and skipped scope

- `drum909`: optional `../schwung-9W9/src/dsp/er99_engine.c` comparison source absent.
- `drum808`: optional `../schwung-8W8/src/dsp/sc808_engine.cpp` comparison source absent.
- The sequencer test passed its available checks but explicitly skipped the TB-3PO comparison because `../schwung-tb3po/src/dsp/tb3po.c` was absent.
- The runner printed its ordinary SMK-37 Pro package skip because the expected `build/smk37` app/loader and AC79 SDK inputs were unavailable in that default location. This inventory makes no native package or physical-device claim.

All 59 scenario tests and `perf-scratch` passed. [Machine-readable attribution](attribution.json) retains all 561 named result rows, durations, and failure categories. Independent review reconciled the counts, checked actual LSan diagnostics and baseline receipts, and found no unsupported causal attribution.

## Evidence handling

The files here contain concise text logs, receipts, compiler/profile metadata, and source hashes. No executable, firmware, screenshots, or large DSP traces are included. Workspace, runtime, and cache path prefixes are normalized to `<candidate>`, `<baseline>`, `<validation>`, `<release-inputs>`, `<python-runtime>`, and `<playwright-cache>`; failure text, measured values, hashes, and exit codes are preserved. A credential-pattern scan of 601 source logs found no matches. The original unnormalized records remain in the task validation directory.

No repository commit, push, native build, or device action was performed by this validation worker. The root task owns final extension verification and delivery.
