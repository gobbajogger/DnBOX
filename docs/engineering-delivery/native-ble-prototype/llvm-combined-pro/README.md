# LLVM Pro with the native WL82 Bluetooth stack linked

Local, opt-in emulator work on source e50ceae7a118fe44b743a7ff13dcf8cf2efed236.
The real native ChoralRoot WL82 peripheral driver, protocol stack, RF setup
data and IRQ wrappers are linked into the DnBOX app by PI32 LLVM 23.1.6-2.
The package's decoded legacy controller block is erased. Neither
controller ran side by side. The supported firmware defaults are unchanged.

- Linked radio-off app: 552,272 B, 400 B app flash spare, 944 B pool margin.
  Native-only data occupies 0x01C02800–0x01C04D2F, inside the unoccupied old
  controller's RAM window. IRQ and RF text are real, not substituted with a stub.
- Strict Pro cold run, no-play, radio off: reached USB enumeration at 653 ms,
  ran 5.5 seconds with peak 4.350 ms, zero failures on 427 scored DMA flips,
  zero firmware XRUN or guard, and zero virtual NOR write/erase. DMA trace hash
  `682da6b7d71e8664585480f126a654427a0c01046101af863fc1651d82872fb5`.
- Emulator-only radio gate variant links at 552,360 B (312 B flash spare).
  Its four-word scratch SRAM challenge has no writer in the firmware, which
  leaves RF unarmed without the dedicated emulator fixture. Its exact ELF
  `0cd2334956678f2a81ae624b6651f17fd683211417480d37f1c0209525c3203f`
  must not be used on hardware.

The RF-off idle result is **not** Bluetooth playback, BLE timing, or active
virtual-peer proof. The no-controller build still uses the guarded XIP
fallback for the copied audio path, so it cannot be compared directly with
the legacy-controller timing run. A new native SRAM-execution ownership policy
must be proven without weakening guard or conflating timing variables.

Not production: single unbonded peripheral only, no SMC central or two-peer
qualification, no verified RF trim/calibration or real peer, and no full
transport or DNR3 reply qualification. Note-off/TX priority and shared
radio/Timer5 retirement must be tested before activation beyond virtual diagnostic
work; in particular retirement must invalidate a cached peek before a resumed
radio pop. Real BLE-capable emulator work requires accurate SMK package/SPL
and ISA execution, then actual peer advertising, connect, discovery,
MIDI, disconnect and reconnect. Preserve the legacy default and its opt-in
two-peer behavior.

## Source-only reproduction

1. Build the object from [ChoralRoot 47a2d804](https://github.com/Quixotic7/ChoralRootFM1/tree/47a2d8048fb43b35a667135836bce46da7310ad9)
   using [radio-object/build.sh](radio-object/build.sh), exact public LLVM above,
   the checked-in IRQ shim, and ChoralRoot
   `firmware/hal/{fm1_ble.h,fm1_ble_rf.h,fm1_rf_cal.h,fm1_vco_pick.h}`.
   Copy DnBOX `firmware/hal/{fm1_cc.h,fm1_time.h}` to the same work
   include directory. Obtain `chip/ble_rf_tables_v15.h` from
   [Felucca BSP 1469240](https://github.com/joakimeriksson/felucca-bsp/tree/1469240242ff4bd7a5d8b0fe4ea910cb3c894daa),
   keep the Apache-2.0 notice, and name it `ble_rf_tables.h`. Only change the
   program declaration from `uint8_t ble_rf_prog` to
   `uint8_t BLE_RF_RES ble_rf_prog`. No RF table is redistributed here.
   Expected exact object SHA-256
   `fa4c586e43b51140ae6390ff00d292d28b4d8fb874a7f8ad43272631c63ee983`.
2. Use isolated DnBOX e50ceae with the prior scratch compatibility patch
   `pro-compiler-compat-scratch.patch`, not the legacy controller's runtime
   relocation experiments. Apply
   [scratch-native-combined.patch](scratch-native-combined.patch).
   Set up generated fixtures as described by the original Pro setup. The
   scratch patch expects this radio object at `/tmp/dnbox-combined/native-radio.o`.
   Copy the binding, link helper and two legacy-parser include files in this
   folder and the four native MIDI headers from the parent prototype into
   `firmware/src/ble/`; the stage header is at the same path in this draft.
3. Build with the original Pro nightly-direct settings, pinned SDK/input
   hashes and `-DDNBOX_DIAG_NATIVE_BLE=1`. Keep the ordinary build and ROM
   checks. Do not use the installer or insert `ctl.img`. Verify the block is
   empty via `add_ctl.controller_of(add_ctl.logical_of(package)[1]) is None`
   after normal package validation. The radio-off replay pins the published
   Pro OTA loader 720852f674d93ad2c729a7996253b71932691d5b0611139af50c9d1fbdcdaaa4
   and the same virtual fixtures as the previous LLVM idle.
4. Only for a separate BLE-model guest test, apply
   [virtual-radio-gate.patch](virtual-radio-gate.patch), place its HAL header
   in `firmware/hal/` and add `-DDNBOX_DIAG_NATIVE_BLE_VIRTUAL=1`. Do not
   distribute firmware or place the authorizing fixture on a real device.
