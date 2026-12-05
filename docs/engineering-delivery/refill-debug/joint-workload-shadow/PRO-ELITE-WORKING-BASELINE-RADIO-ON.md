# Working baseline: V3-P0-LLVM-BT-ENGINES-PRO-ELITE

Use these exact combined sources for new **Pro and Elite** work and run the
two boards in parallel. Every new emulator or hardware playback test must
have Bluetooth active; past radio-off runs are historical evidence only.
This is a radio-on functional engineering baseline, not a heavy-playback
qualification or a change to any shipped firmware.

The two models use the same PI32v2 LLVM 23.1.6-2, AC79 SDK V1.2.14, native
WL82 Bluetooth stack and DSP sources in the
[combined build recipe](LLVM-NATIVE-BT-COMBINED-BUILD.md). Elite uses an
explicit virtual-only [model port](ELITE-NATIVE-BT-VIRTUAL.patch.txt) with
`DNBOX_NATIVE_BLE_ELITE_VIRTUAL=1`, the respective `elite` model argument
and output profile `v3-p0-engines-llvm-native-bt-elite`. Pro is unchanged.
Both packages have eight validated regions, native Bluetooth linked, and
the legacy controller block erased. Both retain independent non-executable
radio/audio scratch boundaries and the full 158,400-byte delay ring.

| Model | ELF SHA-256 | FWSC SHA-256 |
| --- | --- | --- |
| Pro | `214061fd550e8f48653b111d4e376f5e7c1f00cfa8989c64d3c94071920d5e47` | `9a9c631dfa039e0047a810d3a662cc4f5561bdbb8509aaba4a996bb2bbba3c04` |
| Elite | `e606fa7a534edba3cdfe9f1cf3fec3c48e007de7ff4a96003ecb765707725db7` | `ca2d681e4c6f04da56950d97724224609f3486579d2b85e42b6726c064b8c167` |

## Verified with Bluetooth active

The exact packages ran in parallel in the functional emulator with the
same virtual BLE peer. Each advertised, connected, completed discovery and
subscription, and received all 32 modeled connection events. The subject
note-on and note-off entered firmware on BLE MIDI cable 1. Each reported
31,961 non-silent frames out of 44,100 captured, acknowledged disconnect,
and resumed advertising. The air traces are byte-identical (SHA-256
`5c07ef1933d34075d0899985db4677cc87ed4c8aad924b57665c011563688ca5`).
Both reached the planned 650 million CPU0 instruction stop. The peer script's
final wait reports no connection after the acknowledged disconnect; this
is not a reconnect or two-peer test.

Reproduce with w0ts/fm1-emulator `e068add1b9a47449d6f31aa33ef0e4349539b5b9`,
the [existing rearm patch](../../native-ble-prototype/llvm-combined-pro/w0ts-smk-virtual-rearm.patch),
then the [paired model/eight-region admission delta](SMK-PAIRED-RADIO-RUNNER.patch.txt)
in its `rust-emulator/` directory. Build the headless `diagnose` example.
Set `FM1_NESTED_IRQ=1`, `FM1_BLE_CENTRAL=script`,
`DNBOX_NATIVE_BLE_FIXTURE=1`, `DNBOX_EXPECT_MODEL=pro|elite`, and the
[BLE MIDI peer script](../../native-ble-prototype/llvm-combined-pro/peer-music-909.script)
as `FM1_BLE_SCRIPT`. Verify exact package/ELF hashes and model identities
before launching each guest; capture separate logs.

**Not yet qualified:** radio-on heavy arrangement, calibrated refill
timing and independent missed-refill evidence, physical devices, central
or multi-peer behavior. The functional runner's CPU instruction and
nominal audio clocks are not a calibrated deadline witness. Do not use
the historical radio-off numbers to fill this gap.
