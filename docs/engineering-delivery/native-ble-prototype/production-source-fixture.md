# Native BLE ingress against production DnBOX MIDI code

This opt-in **host** fixture uses verbatim excerpts from the normal firmware's
`usb.c` MIDI input queue/link marker and `ble.c` SysEx switch. It joins those
production functions with the prototype codec, radio-to-Timer5 queue, and
exactly-once Timer5 adapter. It uses no hardware or actual radio driver. The
normal firmware still uses the existing Bluetooth controller. No standard build
input was changed.

Testing the real parser found a bug the mock accepted. Upstream's terminal
event carries the last body bytes and end together. DnBOX's stream parser only
appends bytes when end=0. Passing the event through discarded those bytes and
broke Device Inquiry. The app binding now delivers the final body first and
terminates the frame separately. The fixture fails again when that split is
removed.

Verified cases:

- The production FIFO displaces a CC for Bluetooth Start under full-queue
  pressure. A blocked Note On retries admission without reapplying APC state.
- An all-protected full ring holds reconnect MIDI behind the one cable-1
  link-end marker. Old pending Note On, partial SysEx, pending inquiry reply
  and old TX callback are retired. Existing USB releases stay in order.
- Real production inquiry and MMC handlers fire exactly once, and DNR3
  demux receives body/end/abort in the expected format. DNR3 itself is a probe
  at this boundary; full DNR3 reply transport and session identity are not tested.

```sh
# From a checkout of this draft:
python3 docs/engineering-delivery/native-ble-prototype/run_native_ble_app.py .
python3 docs/engineering-delivery/native-ble-prototype/run_native_ble_app.py . \
  --ble-codec /path/to/pinned/upstream/firmware/src/ble
```

Strict warnings and UBSan passed both direct and actual upstream encoder/decoder
paths. Tested ChoralRoot v0.46 SMK-37 `47a2d8048fb43b35a667135836bce46da7310ad9`
and Optimist `d562db7433b91057784ea8da9aae2e462276096a`. Exact production
excerpt SHA-256: USB `48357ecb246bdd518d25469efaa38ea2cee2e2cdc2fa3f0271d066735d0b9cb8`,
BLE SysEx `aa077ea188ae84284298063366151865eb61cdfb14d21481ff52c7dcf4306e11`.

Remaining: use native connection identity for DNR3 and SysEx output (existing
DNR3 copies legacy `ble_r.host.h.conn`), bind IRQ and notification lifecycle
in an explicitly isolated build, and test actual virtual peripheral + central
and reconnect. Do not enable this simultaneously with the legacy BLE MIDI
writer, borrow overlapping RF/NOR layouts, or treat the host result as radio,
audio, hardware, or two-peer qualification.
