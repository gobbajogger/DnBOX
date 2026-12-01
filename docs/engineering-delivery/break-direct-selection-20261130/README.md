# Direct BREAK sound selection restored

The 30 November 2026 user request supersedes the older firmware preview-before-choosing behavior: turning LOOP A or LOOP B must select that sound immediately, as in build 0.0.26. SCALE and PATCH are no longer confirmation/cancellation steps for changing a BREAK sound.

## Source and behavior

- Reference: [`release/0.0.26`, `94197fc8`](https://github.com/gobbajogger/DnBOX/blob/94197fc839b00aff47b98ca02f3c6396e4a6eabf/firmware/src/app/ui.c).
- Integration base: `e7333f30f62628a4b11488e4b177bc8be3321eef`.
- Production fix: [`dec9c6b8e723a05b98dad8c2249a2a4bfe97ff0e`](https://github.com/gobbajogger/DnBOX/commit/dec9c6b8e723a05b98dad8c2249a2a4bfe97ff0e), tree `0714ada87cebf59389d8607644b499a0143f9e0d`.
- The initial local commit `d02ba596` has the identical complete tree. GitHub assigned different commit metadata; the retained native builds use the canonical public `dec9c6b8` stamp.

The fix removes the UI chooser state, staged-value override, encoder interception, confirmation/cancellation interception, and preview prompts. K5/K6 and the list controls now use the existing direct parameter setter. Each encoder event moves one named sound, clamps at the available endpoints, updates the chosen pattern bank and dirty state, publishes the loop, and invalidates its waveform. Existing held-voice snapshots and count-change deferral remain engine-owned. Ordinary waveform, bank labels, playback status, slice editing and footer rendering are preserved.

The low-level engine audition API remains covered by its existing tests; changing a sound no longer calls it. No DSP algorithm, sample content, build flags or displayed firmware version changes.

## Focused verification

| Check | Result | Evidence |
|---|---|---|
| Initial physical-encoder reproduction on unchanged integration | Expected failure at immediate selected-slot assertion | [Baseline log](host/baseline-red.log) |
| Direct selection | 216 checks passed | [Log](host/direct-selection.log) |
| BREAK family layout and footer | 15 actual captures; checks passed | [Log](host/family-layout.log) |
| Actual waveform snapshots and held-count deferral | Passed | [Log](host/outline-snapshot.log) |
| Explicit engine audition, MIDI takeover and storage identity | Passed | [Log](host/engine-audition.log) |
| Physical BREAK routes | 17 checks passed | [Log](host/physical-routes.log) |
| Actual preview decoder and snapshot interruption | Passed | [Decoder](host/engine-preview-decoder.log), [snapshot](host/preview-snapshot.log) |
| Full-suite registration | 7/7; new regression registered once in class G | [Log](host/suite-registration.log) |
| Independent production/test review | No actionable findings | [Review](review.md) |

The direct-selection test drives real encoder/button events. It checks immediate stored selection before any audio callback or confirmation, both banks and themes, independently decoded sample identities, peer-bank isolation, the remaining BREAK settings, stopped and playing operation, held input, repeated turns, boundaries, and normal SCALE/PATCH navigation. Eight [native framebuffer captures](screens/) cover stopped/playing A/B in both themes; representative frames were visually inspected.

The three former UI preview/confirmation tests are intentionally replaced by this direct-selection regression. Their retired behavior contradicts the current request. MIDI and waveform fixtures retain the engine-level interruption, restoration and storage-identity checks by calling the audition API explicitly. Other test assertions and thresholds are unchanged.

## Native build and memory fit

Both models built from the clean public production commit with the unchanged shipping 0.0.31 profile, pinned Clang and verified SDK inputs. Application and ELF stamps match `dec9c6b8`; the displayed version remains **0.0.31**.

| Measurement | Elite | Pro |
|---|---:|---:|
| Application size | 550,956 B | 550,948 B |
| Free XIP | 1,716 B | 1,724 B |
| Free ordinary RAM | 752 B | 752 B |
| Pool reserve | 8,192 B | 8,192 B |
| Margin above pool reserve | 688 B | 688 B |

Compared with the published baseline, each model saves **1,164 B of application flash and 4 B of ordinary RAM**; pool usage is unchanged. The published baseline and integration base have identical build-input paths. [Native summary](native/native-summary.json), [commands and hashes](native/native-build.json), [Elite log](native/logs/native-elite.log), [Pro log](native/logs/native-pro.log), and compressed link maps retain the proof.

The subsequent test/evidence commit changes no firmware or build inputs. These are focused host tests and native compile/link/fit results. They do not claim physical keyboard testing, a full product gate, a release package, or installer publication.

## Reproduce the focused checks

```sh
sh tests/host/ui_break_direct_select_test.sh
sh tests/host/break_family_layout_probe_test.sh
SMC_UI_TEST_FILE=tests/host/break_outline_snapshot_test.c SMC_UI_OUT=build/host/break-outline sh tests/host/smc_ui_test.sh
SMC_UI_TEST_FILE=tests/host/break_preview_midi_test.c SMC_UI_OUT=build/host/break-audition sh tests/host/smc_ui_test.sh
SMC_UI_TEST_FILE=tests/ui_inventory/break_routes.c SMC_UI_OUT=build/host/break-routes sh tests/host/smc_ui_test.sh
python3 -B tests/host/test_break_suite_registration.py
```

Use the pinned native commands and environment in `native/native-build.json`; prerequisite recovery and the shipping profile are documented in the [existing reproduction notes](../nightly-20261130/native/reproduction/README-reproduction.md).
