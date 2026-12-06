# Native BLE migration checkpoint

This documents the initial unlinked host prototype, not an installable controller. For the later linked diagnostic and policy, see the [combined Pro receipt](llvm-combined-pro/README.md) and [firmware dependencies](../../FIRMWARE-DEPENDENCIES.md).
It adapts the MIDI stream and DNR3 SysEx framing between the Native BLE codec and
DnBOX BLE-MIDI cable 1. It leaves the legacy Bluetooth controller and SDK pins unchanged.

Host-verified against ChoralRoot SMK-37 v0.46
(`47a2d8048fb43b35a667135836bce46da7310ad9`) and Optimist
(`d562db7433b91057784ea8da9aae2e462276096a`). With BLE_SRC set to the
directory containing the upstream ble_midi.c and its headers, run from here:

```sh
cc -std=c11 -O2 -Wall -Wextra -Werror -I"$BLE_SRC" test_native_ble_rx.c "$BLE_SRC/ble_midi.c" -o /tmp/dnbox-verify-native
/tmp/dnbox-verify-native
```

The adapter fixtures cover bidirectional framed SysEx, timestamps and wrap, MIDI
clock during SysEx, backpressure, disconnect abort and malformed tails.
Eleven upstream host fixtures passed, including a scripted RF replay covering
32 trim sets; no physical radio was used.

## Required before enabling

- Preserve Timer5 as the MIDI producer by staging the radio IRQ traffic through a
  bounded queue. Invalidate queued traffic on disconnect and verify held-note
  cleanup and real-time message priority under backpressure.
- Keep USB/TRS, APC and DNR3 behavior; qualify peripheral MIDI, SMC central and
  reconnect. The pinned upstream peripheral prototype has one link; missing native two-peer
  parity blocks qualification. Legacy two-peer is a historical control, not a substitute.
- Do not copy upstream RF calibration or bond flash locations: some overlap
  DnBOX sample and preset storage. Verify the source and notices for all radio
  data, then prove a DnBOX-specific layout and unchanged packaging safety gates.
- Build for Elite and Pro; confirm actual virtual BLE peers (an emulator skip is
  not a pass). Compare Bluetooth on and off with the same active MIDI, independent
  DMA evidence and the unchanged 10.809 ms/zero-guard/zero-dropout release gates.
