# Combined Pro engineering build: newer LLVM + native Bluetooth

This exact emulator-only Pro build includes the V3-P0 DSP changes, the
smaller S1 oscillator helper, the generic S1 attack-envelope optimization,
and isolated Chicago, Miami, and 909 changes. It links successfully and its
decoded FWSC contains **no legacy controller**. This is a source/build
checkpoint, not a playback-qualified release or a change to any shipped
default. The alternate direct oscillator shortcut is intentionally not
included: its later Bass B peak needs diagnosis and a targeted fix.

## Source and inputs

1. Reconstruct the DSP source using the first two steps in the
   [historical V3-P0 receipt](WORKING-PERFORMANCE-BASELINE.md) (V3, grouped
   S1 noise lookup, 808 compact meter). Retain the already integrated
   native Bluetooth source, generated-linker support and independent
   radio/audio scratch regions from that source.
2. Apply in order:
   [S1 scalar shaping](S1-SHAPE-SCALAR.patch.txt),
   [S1 generic attack outline](S1-GENERIC-ATTACK-OUTLINE.patch.txt),
   [Chicago finite checks](CHICAGO-MP4-FINITE.patch.txt),
   [Miami quiet odd ramp](MIAMI-ZERO-ODD.patch.txt), and
   [909 local recurrence](909-TILE-LOCAL-DC.patch.txt).
3. Use PI32v2 LLVM release 23.1.6-2 (Linux x64 archive SHA-256
   `b9aa6878a3e9863d54f7dea96ec5dd2e4f438b02a1503f7b042fa601bb5e4c22`),
   the drop-in wrapper at pi32v2-isa `058b89bb835d12b194a9f13f51ec153c1d6cc24b`,
   AC79 SDK V1.2.14, the original synth inputs and pinned 906-preset/five-BREAK
   fixtures. This build used the published compiler-rt builtins and built
   the wrapper runtime from the pinned ISA source. Use the same pinned
   vendor include headers. No vendor compiler binary was used for this image.
4. Rebuild the deferred radio object following the
   [native radio recipe](../../native-ble-prototype/llvm-combined-pro/README.md)
   and [deferred startup handoff](../../native-ble-prototype/llvm-combined-pro/radio-on-midi-playback.md).
   Inputs are ChoralRoot `47a2d8048fb43b35a667135836bce46da7310ad9`,
   Felucca RF table `1469240242ff4bd7a5d8b0fe4ea910cb3c894daa`, approved
   include/IRQ shims, and the same LLVM compiler. The radio object for
   this checkpoint, rebuilt twice with identical bytes, hashes to
   `ca3bb4871a61e395da8ca9fb84922696aad697104a2f00475cfcac270cdbde98`.
   Pass its exact path and SHA as `DNBOX_NATIVE_RADIO_OBJECT` and
   `DNBOX_NATIVE_RADIO_SHA256`. No radio object or radio table is included here.
5. Build with the
   [guarded diagnostic builder](../../synth-one-realtime-handoff/guarded-dsp/build-diagnostic.py),
   model `pro`, profile `v3-p0-engines-llvm-native-bt-pro`, the complete
   [flags](V3-P0-LLVM-NATIVE-BT-ENGINES.flags.txt) and
   [per-unit settings](V3-P0-LLVM-NATIVE-BT-ENGINES.settings.json).
   In the standard guarded build environment set `X0X_S1C=1`,
   `X0X_SYNTHONE_PATCH=1`, `X0X_FITTAB_IN_APP=1`, `X0X_FITTAB_RODATA=1`,
   `DNBOX_DIAG_CHICAGO_TABLE_FIXED64=1` and `X0X_GEN_CACHE=0`, and pin
   `DNBOX_LOCAL_S1_906_PACK` and `DNBOX_LOCAL_FIVE_BREAKS`.
   The Miami flag is deliberately scoped to the Miami translation unit.

## Verified link receipt

| Evidence | Result |
| --- | --- |
| Pro app image / XIP spare | 546,840 B / 5,832 B |
| Static RAM allocated / cap | 94,460 / 99,840 B |
| Audio pool allocated / cap | 125,776 / 132,864 B |
| Native controller / legacy controller | Native symbols linked / legacy block absent |
| ELF SHA-256 | `214061fd550e8f48653b111d4e376f5e7c1f00cfa8989c64d3c94071920d5e47` |
| FWSC SHA-256 | `9a9c631dfa039e0047a810d3a662cc4f5561bdbb8509aaba4a996bb2bbba3c04` |
| Flags SHA-256 | `cca05959d095934fbc6e3d5ff00228cf397d0e6b2ed94a47ab2a2b75b57ad218` |
| Settings SHA-256 | `15e2b00f3a06127e46844483c9ca99bf266ba0f71061c283aa6e4350937ea87d` |

The isolated S1 scalar change improved all four short Miami/Chicago control
placements with bit-identical audio; the isolated envelope change improved
both short Miami placements with bit-identical audio. Those tests used the
historical comparison toolchain/controller, not this combined image. Chicago,
Miami, and 909 passed separate host PCM/state equivalence tests; passing
the link does not establish a timing gain or prove admission on this image.

Still required: exact-image emulator runs, both lane placements, active-radio
functional and calibrated DMA evidence, playback and guard qualification,
and an Elite-compatible port. The currently guarded native profile supports
Pro only. Do not substitute legacy builds or weaken any gate to claim a
combined-profile pass. No firmware binaries or hardware actions.
