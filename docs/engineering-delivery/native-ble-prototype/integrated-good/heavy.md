# Short heavy tape on the merged LLVM/native-Bluetooth build

Same Pro #867/#900 held project in both lane orders, same strict 360 MHz emulator, same 12 USB MIDI note events and same 4,500–8,500 ms scoring window per arm. Full audio mix, Delay, Room, Phaser, kits and BREAK assets kept. **Radio is off in these timing captures.** The active-radio MIDI proof used a separate functional simulator and does not qualify these numbers for active Bluetooth. Source profile `native-phaser-flags.txt` carries the tested additional exact guarded Phaser work reduction.

| Held pair | Legacy compiler + legacy BLE | LLVM + native BLE linked | Also guarded Phaser | Guarded Phaser increment |
| --- | ---: | ---: | ---: | ---: |
| #867/#900 | 13.832 ms | 13.749 ms | **13.549 ms** | 0.200 ms |
| #900/#867 | 13.824 ms | 13.782 ms | **13.578 ms** | 0.204 ms |

Within each native pair, the guarded Phaser capture's PCM is byte-identical to the preceding native build. Across the native pair, 351 independent full-capture failures out of 687 witnessed edges, 176 XRUN and one guard, unchanged. Both native builds miss all **344/344 active-window refills** in each order; the legacy control misses all **345/345**, not a reduction in miss rate. Different boot phases and loaders mean the legacy/native columns compare entire builds, not isolated compiler or Bluetooth savings. The guarded Phaser arm shifts its DMA start by about 5.9 µs within the native pair; these are peak receipts, not an isolated operation-cost attribution. All six NOR images stayed unchanged; no hardware.

The guarded-phaser host comparison on the current audio source preserves exact PCM and normalized engine state across all 906 bank entries and 14 directed edits. Raw hashes in [the host receipt](host-phaser.txt). Its implementation carries the original bounded-angle proof and the original fallback for uncertified angles and sample rates. There are no separate "Phaser unroll" or "guarded Phaser" savings to add again. The combined profile with the additional flag is **still about 2.74–2.77 ms from 10.809 ms** on these two held rows. Full active-radio timing, both models, and the rest of the matrix remain open.

The same guarded Phaser application also passed a separate functional active-radio replay: 32/32 connection events, subscribed, received and enqueued Note On and Off, 32,531/44,100 non-silent frames, clean disconnect. [Exact package and witness hashes](phaser-active-radio.json). This still is not heavy playback timing with active radio.
