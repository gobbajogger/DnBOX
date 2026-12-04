# Firmware dependencies and update status

These are the build inputs, not installation requirements. A newer upstream release
is a candidate, not a change to the supported build or an existing Nightly package.
Archived test receipts and release records retain the pins and results they measured.

| Dependency | Supported build baseline | Update status |
| --- | --- | --- |
| PI32v2 toolchain | JieLi Linux `20260730.1`, Clang 4.0.1 for PI32v2. The [JieLi package server](https://pkgman.jieliapp.com/s/linux-toolchain) is the vendor feed. | [PI32v2 LLVM 23.1.6-2](https://github.com/jvitkauskas/pi32v2-llvm/releases/tag/pi32v2-23.1.6-2) is an experimental replacement. [The Pro preflight](engineering-delivery/s1-combined-20261202/dual-arrangement/three-minute-soak/pro-compiler-llvm-23-1-6-2-preflight.md) measured 12,256 B less app flash but did not pass the normal build's safety checks or qualify playback. |
| Firmware packaging SDK | [JieLi AC79 SDK tags](https://gitee.com/Jieli-Tech/fw-AC79_AIoT_SDK/tags): `AC79NN_SDK_V1.2.14_2026-10-13`, commit `5fa84a9b2f723a5e9337ad79dc2ad741fc98fe2d`. [The build](../tools/build.py) checks three packaging inputs by SHA-256. | V1.2.14 is already selected. It is separate from the SDK input for building the controller. |
| Bluetooth MIDI | The in-app BLE-MIDI host uses a separate JieLi controller image and the [DnBOX host/controller interface](../firmware/hal/x0x_ble_abi.h). [The local controller build](../ble/ctl/fetch_sdk.sh) has its own V1.2.1 SDK commit and input hashes. Use the exact controller required by the package; for example, [the 2026-11-30 build receipt](engineering-delivery/nightly-20261130/native/reproduction/README-reproduction.md) identifies the controller by SHA-256. | [fm1-base](https://github.com/charlesvestal/fm1-base) and [ChoralRoot v0.46-smk37](https://github.com/Quixotic7/ChoralRootFM1/releases/tag/v0.46-smk37) are upstream comparison sources, not supported DnBOX replacements. A matching controller file or a successful build alone does not qualify a stack migration. |

Review upstream toolchain, SDK and Bluetooth changes weekly. Compare exact releases,
commits, and hashes; report relevant changes and required qualification without
changing pins, publishing firmware, or installing anything automatically.

Toolchain or SDK candidates must pass both Elite and Pro native builds and package
verification, including copied-code placement, loader compatibility, and unchanged
release gates. Bluetooth changes also need model-matched controller acceptance,
peripheral and SMC central/reconnect checks, and playback tests with Bluetooth on and
off. Use matched playback inputs and report deadline, guard, and independently
witnessed DMA failures. See [BUILDING.md](../BUILDING.md) and the [Bluetooth build
guide](../ble/README.md).

The [native BLE prototype](engineering-delivery/native-ble-prototype/README.md)
passes host MIDI and SysEx checks against the pinned ChoralRoot and Optimist codecs.
It is not linked into firmware; the current Bluetooth path stays supported.
