# Native BLE Timer5 host hook

This is an unlinked prototype that connects the bridge and staging queue to
injected Timer5 operations. It keeps one pending MIDI packet for queue admission
retries; it does not repeat parsing, APC classification or SysEx side effects. It
waits for the BLE-only link-end marker when that marker is backpressured, clears
stale pending packets after disconnect/overflow, and does not release the next
link's MIDI ahead of the old-link marker.

```sh
cc -std=c11 -O2 -Wall -Wextra -Werror -fsanitize=undefined \
  -I firmware/src/ble docs/engineering-delivery/native-ble-prototype/test_native_ble_timer5.c \
  -o /tmp/native-ble-timer5
/tmp/native-ble-timer5
```

This executes the real prototype codec and staging queue with a model for the
production FIFO operations. In actual firmware bind only Timer5 to
`midi_in_put`, APC feedback, existing SysEx, and
`midi_link_check(&ble_link_st, up, 1)`. Inspect the pending marker bit on
return. The test is not linked to production `usb.c` and does not qualify actual
interrupt priority, BLE peers, MIDI timing or audio. See
[production handoff](production-handoff.md).
