# Firmware dependencies and update status

New firmware implementation, native optimization and qualification must use **PI32v2
LLVM 23.1.6-2 and the native WL82 Bluetooth stack together in each image**. Use
vendor-compiler or legacy-controller images only as separately labeled historical
controls. If the combined stack is blocked, report the blocker rather than falling
back. This is the required target, not a qualification result, installer change, or
change to already published Nightly packages. Keep archived pins and measurements intact.

| Dependency | Required target for new work | Evidence and historical controls |
| --- | --- | --- |
| PI32v2 toolchain | [PI32v2 LLVM 23.1.6-2](https://github.com/jvitkauskas/pi32v2-llvm/releases/tag/pi32v2-23.1.6-2) (use the exact release and record the input hash). | JieLi Linux `20260730.1` (Clang 4.0.1) is historical. [The compiler-only Pro preflight](engineering-delivery/s1-combined-20261202/dual-arrangement/three-minute-soak/pro-compiler-llvm-23-1-6-2-preflight.md) measured 12,256 B less app flash but did not pass ordinary safety checks or qualify playback. |
| Firmware packaging SDK | [JieLi AC79 SDK tags](https://gitee.com/Jieli-Tech/fw-AC79_AIoT_SDK/tags): `AC79NN_SDK_V1.2.14_2026-10-13`, commit `5fa84a9b2f723a5e9337ad79dc2ad741fc98fe2d`. [The build](../tools/build.py) checks three packaging inputs by SHA-256. | V1.2.14 is already selected. It is separate from the SDK input for building the controller. |
| Bluetooth MIDI | Native WL82 BLE stack based on ChoralRoot SMK-37 v0.46 (`47a2d8048fb43b35a667135836bce46da7310ad9`), linked into the app. Pin the source, RF inputs and object hashes using the [combined Pro diagnostic recipe](engineering-delivery/native-ble-prototype/llvm-combined-pro/README.md). Do not fill the old controller block to get past qualification. | The separate [legacy controller build](../ble/ctl/fetch_sdk.sh) uses its own AC79 V1.2.1 source pin. For historical reproduction or an already-published package retain the exact matching controller, as defined in the [2026-11-30 receipt](engineering-delivery/nightly-20261130/native/reproduction/README-reproduction.md). |

Review upstream toolchain, SDK and Bluetooth changes weekly. Compare exact releases,
commits, and hashes; report relevant changes and required qualification without
changing pins, publishing firmware, or installing anything automatically.

The combined pair must pass unchanged Elite and Pro native builds and package, ROM,
loader, memory-ownership and copied-code checks. Prove that the intended native stack
actually runs, and qualify peripheral and SMC central/reconnect, including existing
two-peer behavior. Test Bluetooth on and off on the same pair with matched accepted
work, real SRAM residency where claimed, and independent DMA. Require at most
10.809 ms and zero dropouts, DMA misses, XRUNs and guard activation. A fixture-only
pass, reset, flash fallback, absent required test or legacy-controller run cannot
substitute for a combined-profile pass. Existing package and licensing checks still apply. See [BUILDING.md](../BUILDING.md) and the [Bluetooth build
guide](../ble/README.md).

The [initial host prototype](engineering-delivery/native-ble-prototype/README.md)
was unlinked. The later [opt-in Pro diagnostic](engineering-delivery/native-ble-prototype/llvm-combined-pro/radio-on-midi-playback.md)
linked both required components and played 909 MIDI from a virtual peer with an
emulator-only role fixture. The [reconnect and radio-off control](engineering-delivery/native-ble-prototype/llvm-combined-pro/reconnect-and-strict-off.md)
is complementary evidence, not a calibrated radio-on/off heavy comparison. The
combined pair remains unqualified for release; no distribution or physical-device
write is authorized by this policy.
