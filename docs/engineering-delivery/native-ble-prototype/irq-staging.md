# Native BLE IRQ staging checkpoint

The opt-in staging experiment in `firmware/src/ble/native_rx_stage.h` is not
included or enabled by a firmware build. It moves bounded, ordered MIDI events
from a radio interrupt into the Timer5 consumer without making the radio another
producer for the existing USB/TRS queue. It invalidates pending events on overflow
or reconnect and requires acknowledgement of old-link cleanup before publishing new
MIDI events.

Run the additive fixture from the repository root:

```sh
cc -std=c11 -O2 -Wall -Wextra -Werror -fsanitize=undefined \
  -I firmware/src/ble -I docs/engineering-delivery/native-ble-prototype \
  tests/host/native_rx_stage_test.c -o /tmp/dnbox-native-rx-stage
/tmp/dnbox-native-rx-stage
```

Host tests cover backpressure, stale events, reconnect, overflow, SysEx abort,
simulated held-note release and cursor/epoch wrap. Code-generation probes compile
on both PI32 toolchains. LLVM 23.1.6-2 emits no external atomic calls in that probe;
JieLi 20260730.1 emits `__sync_lock_test_and_set_4` and
`__sync_val_compare_and_swap_4`. Do not enable on either toolchain without
confirming same-core interrupt ordering; don't assume the vendor helpers are
safe or even linked in interrupt context. Verify production MIDI backpressure and
note-off priority before invoking the existing void-return codec callbacks.
No actual BLE peer, linked build or real-time result is claimed.
