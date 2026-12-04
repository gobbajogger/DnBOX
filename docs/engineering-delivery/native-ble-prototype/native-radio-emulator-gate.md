# Native-radio model and SMK-37 guest gate

The pinned [ChoralRoot v0.46 SMK-37 Pro source](https://github.com/Quixotic7/ChoralRootFM1/tree/47a2d8048fb43b35a667135836bce46da7310ad9)
passed 11/11 host BLE fixtures under ASan/UBSan and linked in a diagnostic
flash-placement profile (`FELUCCA_SIZE=0 CR_BLE=1 CR_RAM_VA=0 CR_RAM_NOTE=0`)
with PI32 LLVM 23.1.6-2. The normal RAM-placement attempt linked neither an
installable package nor the performance gate; its object had the real event
and RX IRQ wrappers, but voice code had cross-region links. The diagnostic Pro
image uses 553,664/573,440 B XIP and 95,996/98,304 B ordinary RAM. These are
ChoralRoot figures, not DnBOX consumption or boot evidence.

ChoralRoot's shipped SMK-37 source explicitly disables central mode even though
it has host central tests. Its exact RES2 package extent is
`[0xB0000, 0xB3000)`, overlapping DnBOX-protected data; don't copy its addresses,
bond sectors or package template.

The pinned [w0ts native BLE emulator](https://github.com/w0ts/fm1-emulator/tree/e068add1b9a47449d6f31aa33ef0e4349539b5b9)
built headless. Its 39 selected BLE model unit tests pass: air 5, virtual
central 3, link crypto 4, engine 22, virtual peripheral 5.
That proves the virtual radio model, not firmware using the model. On the exact
SMK Pro package the tool stops with `package identity is not FM-1`; its loader
also lacks the SMK radio resource payloads. Even its FM-1 stock control with
nested IRQ stops at unsupported 0x0081, PC 0x0204384A, so it provides no usable
live control. Don't bypass identity or report a radio-only test as guest proof.

Use the SMK-aware strict emulator's package and DMA handling with a separately
qualified BLE model. Verify actual connect/discover/MIDI/reconnect events and a
known-good guest control, not process exit. DnBOX central requires a different
consumer from peripheral mode: feed slot 0 with `smc_ble_midi_slot`, publish
central-ready to the SMC layer before draining notifications, and retain
six-byte MMC assembly. The pinned Optimist reference reports transport and
MIDI-ready separately and uses the same decoder sink for peripheral ATT writes
and central notifications. Leave the existing two-peer path unchanged.
No DnBOX native driver or package was enabled and no physical radio was used.
