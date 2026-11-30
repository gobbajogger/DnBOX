# Broad host-suite run

**493 registrations passed, 64 failed, and two reported not-run.** The runner completed at 20:47 VLAT on 30 November 2026 with exit 1. All 59 simulator scenarios passed, and `perf-scratch` passed. Scoped runs reproduced each failed registration on the clean baseline, including the intermittent scheduler failure. The full release gate did not pass.

```sh
X0X_TEST_JOBS=4 sh tests/run_tests.sh
```

The run began at 20:10 VLAT from `2743ed2dd109fb4ae555466b6134ef437923bef7` with the candidate edits in the working tree. The six source fingerprints below matched before and after the run and identify the source included in [published checkpoint `39066805439b450c660a99817ef8ed963f7eae01`](https://github.com/gobbajogger/DnBOX/commit/39066805439b450c660a99817ef8ed963f7eae01). Scoped baseline runs used a separate clean checkout at the base commit.

The registered `ui-playback-raster` test passed 45 assertions and 300 framebuffer comparisons. Stable 909 and SMC popup frames each used zero raster rows and zero LCD writes. The `lcd-bounded-tiles` and `ui-layer-restoration` registrations also passed. [All runner results and scoped diagnoses](logs/host-suite-results.log)

## Baseline comparison

| Cause | Registrations | Evidence |
|---|---:|---|
| LeakSanitizer runtime | 21 | The same sandbox error also aborts a minimal sanitized program. BLE capture and the Synth One pack pass on both trees with leak detection disabled. |
| Local dependencies | 6 | Validation fixtures encounter a missing file listed in NumPy metadata. The browser test lacks its managed Chromium binary, and the TouchOSC test lacks Lua 5.1. |
| Historical Git inputs | 6 | Pinned legacy source paths or an archive tag are unavailable in both trees. |
| Existing fixture mismatch | 14 | The same compile flags, outdated function signatures, source extraction predicates or mutation anchors fail on the baseline. |
| Existing behavior assertion | 15 | The baseline reproduces the project reset and legacy format failures, UI snapshot failures and instrument assertions. |
| Scheduler timing flake | 1 | The same `runner-admission` fixture observes `host-build` and `smc-reachability` overlap. In six paired repeats the candidate failed once and the baseline failed twice. |
| Host render timing | 1 | Synth One exceeds the normalized mean limit on both trees. The candidate's three late blocks in the initial suite disappear on isolated repeat. |

`render-timing` reported normalized Synth One means of 0.154 in the full suite, 0.152 on the clean baseline and 0.149 on the isolated candidate run, against a limit of 0.134. The full run recorded two late Chicago/Miami blocks and one late Synth One/SuperJ6 block over 3,869.7 µs. The baseline and isolated candidate runs recorded zero late blocks. The host benchmark measures the UI separately and uses the regular host renderer. Its candidate and baseline ELF files are byte-identical after removing debug data and the GNU build ID. [Host timing logs and executable fingerprints](logs/host-render-timing.log)

The runner recorded `audio-stress` as passed for coverage. Each of the three workloads on both source trees reported zero host dropouts and late halves at the test settings. Each also reported advisory host timing limits FAIL and target timing NOT_RUN.

## Skipped coverage

- `drum909` and `drum808` reported not-run because the external Schwung checkouts were absent. The `sequencer` registration passed its in-tree checks and skipped its external TB-3PO comparison.
- The default package block skipped `smk-package`, `smk-ota-entry`, `smk-ota-entry-model1`, `smk-ota-entry-model2` and `smk-update-loader`. This block requires a configured `AC79_SDK` and the default `build/smk37` application and loader paths.
- Four further conditional registrations require packages in the default paths and were absent: `smk-build-package`, `smk-build-package-elite`, `smk-build-package-mke` and `ble-package`. Direct Elite and Pro package identity, bundled-controller and mocked OTA checks passed at the final candidate hashes. The Pro split-data loader recovery check passed on both the final candidate and published Pro. [Package checks](logs/package-validation.log) · [Split loader checks](logs/split-loader-validation.log)
- `smc-ui-negative`, `smc-interaction-negative` and `smc-multi-peer-negative` run on demand.

Physical hardware validation remains pending.

## Source fingerprints

| Path | SHA-256 |
|---|---|
| `firmware/src/canvas_tape.h` | `06616d71b72a79c6e1b89fcb1e14cb21b899003713e117a541d0dd73ac4306a9` |
| `firmware/src/app/canvas_tape_replay.h` | `3f00ea312260dc56d72f33c68d2ad75ddc708aadcb275b913dae9103c707abed` |
| `firmware/src/app/ui.c` | `7b879cbddebbacda9d0c28210a13d46e0ebca0c4dcd3e006a5de281f1aa7d712` |
| `tests/run_tests.sh` | `d1fdeb6a5dba0322f0c3e488e8c982f6eafcca5ccbf4309eae603b37bd0ad354` |
| `tests/host/ui_playback_raster_test.c` | `23f991b3e1aa10de855922f6b181f1ad66c862bd0994aaf7aae93fe4283898dd` |
| `tests/host/ui_playback_raster_test.sh` | `5470c66a4f691eeda80ee899b0255ebb4d7903a27e55f916710fa81b1c7e9a47` |

[Complete runner transcript](logs/host-suite-full.log.gz) SHA-256 `205d11c3b04536483ef531f7e7ab14a1d87ee804533ba1818ed6368576596f7e`.
