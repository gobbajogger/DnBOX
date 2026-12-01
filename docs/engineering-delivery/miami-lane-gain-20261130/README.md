# Miami boost and per-lane gain

Delivered as [draft PR #1027](https://github.com/gobbajogger/DnBOX/pull/1027), targeting `integration/dnbox-consolidated`.

## Behavior

Miami receives a fixed ×2 output boost (approximately +6.02 dB) on either bass lane, selected from the actual active engine. This is an engineering gain setting, not a claim of measured loudness normalization.

GLOBE → AUDIO adds five independent rows in physical lane order: **909 GAIN, 808 GAIN, BREAK GAIN, BASS B GAIN, BASS A GAIN**. Each runs from **−12 to +12 dB**, in 1 dB steps, with **0 dB** as the default. Existing fader values retain their meaning. Gains follow project save/load, autosave, reset and undo/redo.

The lane trim and Miami boost feed the existing approximately 10 ms gain glides. Dry audio, effect sends and meters include the gain. Mute/solo and the normal master output bounds remain in force. At positive gain, existing compression and saturation can engage earlier.

## Source and compatibility

Base: `e7333f30f62628a4b11488e4b177bc8be3321eef`, the integrated **0.0.31 TEST** source. Native builds and playback checks use local commit `c48859111f0eb7bcc5877ad6f7290847a199a93d`, tree `b317886869b9c71bfea2b06cf99184f673dfb489`. Later delivery commits contain documentation and evidence only.

The [GitHub source checkpoint](https://github.com/gobbajogger/DnBOX/commit/ab5cc76c20e293436bfb7dee4718773f3921aeb5) has that same complete Git tree, verified by API readback. GitHub assigned new commit metadata; the recorded tests were run on the local commit above. `source-provenance.json` records the identity and per-file source hashes.

The five production files are `firmware/app.ld` and `firmware/src/app/{engine.c,engine.h,project.c,ui.c}`. The firmware version remains **0.0.31**. No device was flashed and no installer/nightly release was published.

`settings_t`, `sound_t`, `project_t` and their serialized sizes are unchanged. The spare mixer row stores the `LG01` marker in bytes 8–11 and five gain positions in bytes 12–16. Saved SMC cutoffs occupy bytes 0–4 and remain disjoint. Untagged legacy bytes remain opaque and play at unity gain; the first edit initializes all five gain positions. Tagged positions outside 0–24 are rejected on import and before save. The ordinary mixer still has five parameters; gain is not a new automation target.

## Host verification

| Check | Result |
| --- | --- |
| Gain audio behavior | 462 assertions passed, plus real SMC cutoff coexistence checks |
| Settings UI | 1,051 checks passed; light and amber 240 × 240 captures inspected |
| Project storage/staging | 47,625 checks passed, including the existing 216 power-cut cases |
| Focused regression selection | 10 passed; one independently reproduced baseline failure |

Audio coverage includes all 25 settings on all five lanes, both Miami owners, actual engine switching, dry/send/meters, pan, settled mixing, smoothing, fader zero, mute/solo, invalid commands, legacy bytes, reload and final PCM bounds. UI coverage includes physical row order, signed values, bounds, scrolling, undo/redo and fader isolation. The actual 909 meter changed from 3,631 to 14,458 at +12 dB, then returned to 3,631 on undo and 14,458 on redo.

The focused runner's `project-runtime` check fails at `tests/host/project_runtime_test.c:102`, `reset_during_play: ui_project_reset() == 0`. The unchanged base reproduces the same failure. This remains a baseline limitation; the full suite is not claimed green. Generic SMK packaging in the host runner was skipped because the host checkout had no normal build products; the native builds below separately verify both models.

The first gain metadata layout collided with saved cutoffs. Regression tests failed before the repair and pass with the final disjoint layout, including legal old cutoff bytes that spell `LG01`. The provisional layout was never shipped.

## Native fit and copied-code verification

Exact source builds pass with the unchanged pinned toolchain, SDK, input payloads and 0.0.31 flags. The 8,192-byte pool reserve is retained.

| Resource | Elite | Pro |
| --- | ---: | ---: |
| Application bytes | 552,668 | 552,656 |
| XIP flash free | 4 B | 16 B |
| Ordinary RAM free | 716 B | 716 B |
| Pool margin above 8,192 B reserve | 688 B | 688 B |
| XDATA spare | 114 B | 114 B |
| FITTAB spare | 47 B | 47 B |

Flash headroom is very small. Future changes must repeat the stock builds and fit checks; no memory reserve or timing threshold was reduced for this feature.

Native emulation exposed a linker membership error in the earlier `ea32338f` candidate: `mix_unity_bass` had been renamed to `mix_settled_bass`, while the linker still selected the old name; the new `mix_gain_factor` helper also remained outside copied audio code. Two relative calls from `run_job` consequently targeted invalid relocated addresses. The crash PC and return address match that relocation. The final linker list includes both helpers.

The unchanged `audit-layout.py` fails on that earlier candidate and passes on both final ELFs. Two independent decoders agree on all **7,046 relative transfers**. The verified layout contains **36,888 B permanent code**, **98,440 B delay-backed code**, no software audio queue, and the unchanged 688 B pool margin. RED and GREEN receipts are retained.

## Strict emulator playback

All four final playback runs **PASS**. Each scene ran for 24 simulated seconds at 360 MHz with strict execution and no skipped work: the unchanged loaded Synth One fixture, and Miami A with Chicago B, both kits, BREAK and all five gains at +12 dB. The existing DMA scorer and maximum render limit of 10,809 µs remain unchanged.

| Model | Scene | Peak render | Verified DMA refills | Minimum refill margin |
| --- | --- | ---: | ---: | ---: |
| Elite | Loaded Synth One fixture | 9,825 µs | 2,005 | 1,786.73 µs |
| Pro | Loaded Synth One fixture | 9,834 µs | 2,005 | 1,777.02 µs |
| Elite | Miami, all five gains +12 dB | 9,207 µs | 2,008 | 2,405.23 µs |
| Pro | Miami, all five gains +12 dB | 9,216 µs | 2,008 | 2,396.45 µs |

Every run has zero incomplete/late refills, zero modified active banks, zero firmware late callbacks, zero xruns and zero guard activations. All 22 drum rows triggered. Every one of the 1,550 retired banks after six seconds contains audio. RAM readback confirms Synth One/Chicago with five unity trims in the loaded fixture, and Miami/Chicago with all five trims at `3.981071949` in the gain fixture. The source identity, strict options and all 20 reported artifact hashes were independently checked before delivery.

These scoped emulator checks do not establish physical-device sound quality, measured loudness matching, or hardware qualification.

## Reproduction and evidence

Run the focused host selection from the repository root:

```sh
sh tests/run_tests.sh lane-gain-audio ui-settings-sections pads-in-settings \
  smc-mixer-page smc-mixer-edges storage-scratch smk-storage \
  synth-bus-mute project-stage project-runtime project-save-preflight
```

The final compact storage change was followed by fresh direct audio, UI and project-stage runs; the only later production change is linker membership.

`verification/run_native.py` and `verification/run_emulator.py` preserve the exact verification recipes. Use their `--source`, `--shared-inputs`, `--fixture-root`, `--emulator`, `--expected-head` and output options to supply local paths. The recipes verify the compiler, SDK and payload hashes, build a clean private snapshot and operate on virtual NOR only. Native layout verification uses the existing `docs/engineering-delivery/synth-one-realtime-handoff/guarded-dsp/realtime-playback/audit-layout.py` with `--direct`, the pinned toolchain's objdump and the independent emulator decoder.

`native/native-build.json` records exact commands and artifact hashes. `native/copied-code-audit.json` includes RED/GREEN commands, hashes and outcomes. `host/` retains focused, baseline and regression logs; `screens/` contains native-size UI captures; `regressions/` retains the rejected candidate's native failure evidence. `emulator/` includes final results, exact invocations, the maximum-gain project serializer, run logs and losslessly compressed DMA traces. Decompressing each trace reproduces the original `dma.jsonl` SHA-256 in its result receipt. `evidence-sha256.json` covers all delivered evidence files except itself. Raw machine-local paths in receipts describe the verification environment and are not required repository paths.
