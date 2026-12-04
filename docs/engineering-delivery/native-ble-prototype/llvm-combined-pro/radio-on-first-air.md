# Native Pro radio is observable on simulated air

This is the combined LLVM Pro image, with the native WL82 peripheral driver
and **no legacy Bluetooth controller image**. It is not a physical RF test,
shipping image, or paired playback benchmark.

The earlier fixture address overlapped Timer5 diagnostic state. The scratch
linker now reserves an independent 16-byte NOLOAD range at 0x01C7D300;
actual Timer5 diagnostics occupy 0x01C7C400–0x01C7C4CB. A linker assertion
rejects overlap. The firmware has no way to write the enabling fixture.
The emulator injection is explicit and accepted only for verified Pro package
identity. The combined source also fixes a stale outbound pop: it could
otherwise consume the first packet or SysEx fragment of the next link after
TIMER5 retired the old link. The strict host regression failed without the
fence and passed with it under UBSan.

Final guest package SHA-256
`7d73d7cd4f59c3bf296c6d2b6e794ac96d9870e228ae88732ba326b87ddfc091`,
ELF `be9705bd59f809bd57dd89966a5ccfe3877ef814677f989426c0e77a6f05ae2a`.
App=552,392 B, app flash spare=280 B, pool margin=944 B.
Ordinary build and ROM checks passed.

On [w0ts e068add1](https://github.com/w0ts/fm1-emulator/tree/e068add1b9a47449d6f31aa33ef0e4349539b5b9)
plus the [SMK package and hardware-model patch](w0ts-smk-virtual-peer.patch),
650 million guest instructions maximum, exact Pro package identity and
`FM1_NESTED_IRQ=1 FM1_BLE_CENTRAL=script DNBOX_NATIVE_BLE_FIXTURE=1`:

- 0.410014 guest s: advertising includes BLE-MIDI service UUID.
- 0.410786 s: the scripted peer's scan receives `DnBOX 0201`.
- 0.411710 s: the central sends CONNECT_IND, stored by the modeled radio;
  the native BLE event and RX IRQs run.
- Two connection frames receive no response. State 7 is programmed late, and
  the guest stops at an SPI2 matrix-transfer timing issue (PC 0x02039184,
  about 0.463 guest s). No established link, GATT MIDI or note playback.

See [raw simulated air events](pro-native-advertising-air.txt).
The patched emulator validates exact SMK package layout and CRCs without
renaming it. These platform compatibility changes are scoped to simulation;
old FM-1 defaults remain distinct. The audio witness and exact pairing/time
calibration are not equivalent to the separate strict DnBOX runner.

Use [the prior combined source setup](README.md); apply its virtual-gate
patch, then [tx-and-gate.patch](tx-and-gate.patch) and this updated
`dnbox_native_emu_gate.h`. For the [host test](test-native-tx.c), extract the
exact `dnbox_native_radio_tx_peek` through `nb_tx_retire` definitions into
`tx-excerpt.inc` (stop before `nb_tx_start`) and compile with strict C11
warnings and `-fsanitize=undefined` using the real native SysEx header.
No firmware artifacts are distributed. Next: retain actual SPI2 timing and
track the delayed connection IRQ, then require established GATT, real MIDI
and reconnect before making any radio-on performance comparison.
