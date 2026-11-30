# Final 0.0.31 TEST native and package reproduction

Authoritative firmware source: `8c92eaa1ea45924d7f121b9de7d7db2be8247b0f`, tree `45e6321b7e99c43173737cabb97be6b2b861be08`. Both applications embed the public commit's short stamp. The root workspace's local equivalent was `1607559766002e9f31d66377dd858c5f75dbc563`; it has the identical tree, but is not the stamped build identity. The source checkout used for these builds is isolated and clean.

This directory contains the actual build, composition, package-check and emulator procedures, plus the font-replay template. It contains no SDK archive, toolchain archive, controller input, sample payload or emulator seed. Paths below describe the available local inputs; environment overrides allow equivalent restored inputs. Pin checks remain active.

## Inputs

The `DNBOX_BUILD_INPUTS` directory contains:

| Input | SHA-256 / constraints |
| --- | --- |
| `jieli-linux-toolchains-20260730.1/pi32v2/bin/clang` | `c45189ee624de0430deb0db02e6dce171fb5538e7fe323e3964dc8ac6236240f`; runnable native Clang 4.0.1 |
| Toolchain archive, when restoring | `a1545cddbc451a06bac43eb5cd96d831470c42a97c5c0b1f98879a20fc7647bd` |
| `fw-AC79_AIoT_SDK-AC79NN_SDK_V1.2.14_2026-10-13` | Three packaging files authenticated against `tools/build.py`; archive `929ec0b652c1e246aa066c5ff4bc6068e1fd145501adce30187b8497b93276b6` |
| `nightly-direct-flags.txt` | `033e7b057f845b9f3130719fb081b0642fa68e99f846d61c0c4365df2b23d0fc` |
| `nightly-payloads/s1-906.pack` | 85,380 B; `d5e003e878ab46d6051d6cff16be557fbdfde7fccaa9255e4217bb5ffb51fa43` |
| `nightly-payloads/slot1.img` | 60,237 B; `77ae0a208740797b35f5a92164980e8a48b1529e5c003ff9e706481719500cf8` |
| `nightly-payloads/slot2.img` | 50,061 B; `5c87d668124fff63d092acb0493c94515a9010463c148c0fc9bf522bea0ee947` |
| `nightly-payloads/published-controller.bin` | 61,552 B; `a334208b51f62bc7231ebb76a6de0dfa260033d7f7316e5b92053c540bc1d984` |
| `nightly-payloads/elite-published-ota.bin` | 8,724 B; `800c5ea56487f85c047466ed4e3970b2d070c4f73551582c926e3de82622d4fa` |
| `nightly-payloads/pro-published-ota.bin` | 8,718 B; `67ffe2a63fc555e0462f0e0ab783f510cecb7a64fa870a4d3a1a007644a6b9b4` |

`DNBOX_PACKAGE_ARCHIVE` is the existing `artifacts/nightly-dev` directory. It must retain the hash-addressed 0.0.31 packages and the old 0.0.26 / 0.0.28.1 fixtures pinned in `validate_packages.py`. The 0.0.31 source-package pins are Elite `e1234af807acd0c8720197359b4c469db00bc07cf1afb1b7210f83c45f93e840`, Pro `c4c6d240e0526d6173c972d71263d9f0b2256027ab69a4ea2d994503fc1a120f`.

The public strict emulator executable is pinned to `ed2f411031677c8b0b1d576b5ab23091e607e5b605edfb26fca3f73af612d0e9`. `DNBOX_EMULATOR_FIXTURE_ROOT` supplies the previously qualified `stage/seed.bin` and `stage-pro/seed.bin` from the playback-display fixture. Each new staged image replaces exactly the protected image and XDATA with the final package's bytes; project, sample banks and workload settings remain the existing six-note Synth One 518 + Delay/Room, Chicago, both kits, BREAK and mixer-delay-send-85 case. Final seed/package hashes are recorded before execution.

Host prerequisites: Linux x86-64, Git, Python 3 with Pillow, a native C compiler, Node for package web-parity tests, and the pinned JieLi tools. Original-synth headers are committed inputs authenticated by `tools/check_original_inputs.py`.

## Run in a new output directory

Run the commands from this reproduction directory. Never use `python -O`, which disables the assertion-based package proofs.

```sh
export DNBOX_VALIDATION_OUT=/workspace/scratch/97e11fc05be8/reproduction-new
export DNBOX_BUILD_OBJECT_SOURCE=/workspace/scratch/97e11fc05be8/firmware
export DNBOX_BUILD_INPUTS=/workspace/scratch/5783b5fcc0f0/build-inputs
export DNBOX_PACKAGE_ARCHIVE=/workspace/scratch/617ee0d9cd97/nightly/artifacts/nightly-dev
export DNBOX_EMULATOR_PATH=/workspace/scratch/c97819977719/emu-baseline/public-build/release/fm1-live
export DNBOX_EMULATOR_FIXTURE_ROOT=/workspace/scratch/c97819977719/emu-baseline
export DNBOX_BASELINE_VALIDATION=/workspace/scratch/97e11fc05be8/validation
export PYTHONDONTWRITEBYTECODE=1
mkdir "$DNBOX_VALIDATION_OUT"
python3 -B run_native.py
python3 -B compose_candidate.py
python3 -B validate_packages.py
python3 -B run_emulator.py
python3 -B check_smc_layout.py
python3 -B finish_receipt.py
```

The object-source repository only needs the pinned public commit and its build source closure. Its working files and concurrent evidence changes are never copied. Sparse source inputs include `experiments/original_synth`, `experiments/wobble` and the BLE files used by the locked-settings check. The optional local alternates are read-only; a complete checkout does not need those old workspace object stores.

`check_smc_layout.py` compares actual ELF symbols and maps against the earlier integration build `8de950cef9358805f79a0e0811f947d8e2b99512`. Its initial build artifacts are required for this comparison receipt; the remaining procedures validate the final candidate itself. Native `smc_states` changes from 800 to 588 bytes, freeing 212 bytes of ordinary RAM. Both native application images shrink by 400 bytes.

## Composition and proof boundaries

Use `compose_candidate.py` in this directory. The older display-only composer preserves the old application tail and is unsuitable for the combined Synth One UI change.

The final composer starts with the entire freshly built native application, including its 1,266-byte tail, adds the exact published controller through `package_nightly.compose`, and rebuilds the container with the exact published OTA loader and unchanged XDATA, Synth One bank and BREAK bytes. It verifies final protected-flash equality with the native application plus controller, compares all non-application bytes, and reopens the durable package output. Both preserved loaders are also rebuilt from the pinned source with the existing safe-cleanup profile and must match the published bytes exactly.

The finite checks establish native fit, package integrity, loader/OTA source behavior, font and factory data consistency, idle-call relocation, and two 24-second strict-model loaded playback runs. The mock split/font loader checks enable the safe-cleanup profile; the separate 45-case shadow-admission test exercises its stock portable cleanup profile. Font-cap tests explicitly report their ASan/UBSan and leak-checking environment.

This procedure performs no remote writes or hardware access. It issues no `DEV CHECKED` record, does not run a full product gate, and does not establish physical keyboard boot or latency.
