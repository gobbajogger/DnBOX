# Native BLE production hookup constraints

Normal SMK-37 boot sets TIMER5 priority 4 (above priority 3 ALNK) in
`firmware/src/app/main_fm1.c`. The pinned ChoralRoot native radio event
IRQ45 and RX IRQ29 use priority 2 on core 0. Install and initially mask the
two IRQs with the firmware's proper entry wrappers before vector protection is
locked. Two equal-priority radio IRQs must not nest. Safe Mode TIMER5 uses
priority 1; don't attach the native radio there. The vendor stage probe's
helpers still need a final code-generation check or a proven same-core
load/store implementation before enabling.

On disconnect or staging overflow, publish only the existing BLE link-end
marker via `midi_link_check(&ble_link_st, 0, 1)` in the MIDI path and wait for
admission (bit 1 of ble_link_st marks deferred admission). Finish clearing
native SysEx/feedback before opening the next epoch. MIDI FIFO ordering makes
the engine retire that cable's voices, recording and sync ownership before
subsequent notes. Do not call the all-cable `plat_midi_cut` for this purpose.

Consume ordinary incoming data and APC/SysEx side effects once. Cache any
already classified ordinary MIDI packet while waiting for `midi_in_put`.
Retry downstream admission, not the packet parser. The existing priority rules
can displace lower-priority traffic for note-offs or transport even when the
queue is full; don't use queue occupancy as a substitute for admission. End
the cached attempt if the generation changes. Qualify native two-peer parity and Bluetooth-off playback using the same production
controls on the required combined profile. Legacy two-peer is a historical control,
not a substitute. No live driver or default changed in this handoff.
