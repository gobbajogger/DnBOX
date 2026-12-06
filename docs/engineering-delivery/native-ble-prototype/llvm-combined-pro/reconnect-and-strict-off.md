# Native Pro reconnect and strict radio-off control

Same [exact combined LLVM app](radio-on-midi-playback.md), package f98f2ab…
(no new firmware changes). The native model's scripted central had reused the
previous disconnect reason and refused to send a fresh CONNECT_IND. The
[test-only central fix](reconnect-central.patch) clears a stale reason only at
the start of an explicit new Connect step. A new failure still terminates that
step. The regression failed before the fix and passed afterward; the existing
virtual air, link engine, central and peripheral suites also passed.

With that fixture fix, [the reconnect script](peer-reconnect.script) opens
two real virtual connections. It sends a Bass A note on the first, intentionally
omits its Note Off, terminates, then reconnects, discovers/subscribes again and
plays/releases a 909 note. All 49 modeled connection events received data.
The RAM capture shows the production queue consumed all five records in order:

1. `0x58309119`, first-link Bass A note.
2. `0x00000010`, BLE-only link-end marker.
3. `0x64249919`, the new-link 909 note.
4. `0x00248918`, the new-link release.
5. `0x00000010`, second BLE-only link-end marker.

The [receipt](reconnect-receipt.txt) includes actual GATT outcomes and FIFO
readback (both cursors 5). Non-silent modeled audio: 19,248 of 44,100
recorded frames. No guarantee of rendered tail equivalence, matching physical
air or production central/two-peer operation is implied. Bounded emulator
run stops at the planned 1.2 billion instructions, not a fault.
Air log SHA-256 `f1e0044064e755b0ae2e953e4d7857522de8f4f7339d5730fdb343b008d81b96`.

The same exact underlying LLVM app, gated **off**, also passed an 8.5-second
idle boot on the calibrated strict runner. This strict arm used the pinned
published Pro loader, no legacy controller, and the same cold virtual
idle fixture. Peak 4.346 ms, zero XRUN/guard, 0 failures across 685 scored
DMA flips (687 witnessed), zero virtual NOR writes or erases.
Trace SHA-256 `0a6fb404cd640d8feedf450ea44560ac4b02c660bebd71c7bdf976e646391c1f`.

These are complementary tests, **not a radio-off/on timing comparison**:
the radio-on connection was in w0ts' functional model, which has nominal
44.1 kHz output and uncalibrated instruction timing. Next bridge that model
into the strict SoC's opt-in native radio device, preserving 120 strict ticks
per 24 MHz radio tick, IRQ/DMA causality and guarded memory boundaries.
Require an unchanged disabled-model baseline, then actual BLE peer/MIDI
and strict heavy same-input witness. Keep all supported defaults unchanged.
