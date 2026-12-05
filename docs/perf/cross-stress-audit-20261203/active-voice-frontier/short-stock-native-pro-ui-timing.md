# Short-stock Pro timed LCD and playback control

Compared the original stock 8 KiB image with the short-stock 6 KiB image in the same strict, 8.5-second Pro emulator control. Six held Synth One #656 voices, wet delay and Room, Chicago, both drum kits, BREAKs, fixed-frame MIDI delivery and the same repeated PARA/FX/SEQ/PATCH key tape. Both observed Play at 3559 ms and delivered 6 / 6 fixed-frame note requests with zero fixture failures. Pinned project regions and independently scored DMA edge cadence matched. Both reported zero virtual NOR erases/programs and matched their initial NOR bytes.

- Full PCM bit-exact, SHA-256 `69ab4e62c5c551dc27f84d49d98296937b1fec9d90d1c0384850dde3e04fb7a8`.
- Peak **10.244 → 10.248 ms**, **0 independent DMA misses of 671** each, **0 firmware XRUN / 0 guard** each.
- LCD on-wire **927 → 917 ms** aggregate; UI terminal frame counter **192 → 193**. UI operations were actively charged in both; not a transfer-by-transfer native pixel comparison or audio CPU speedup.
- This is a six-voice control, not the dual-heavy release matrix. Keep original 8 KiB default pending wider legal display coverage (full HOME patterns and loaded BREAK waves), Elite native fit/control, and heavy workload verification. No hardware or Nightly change.
