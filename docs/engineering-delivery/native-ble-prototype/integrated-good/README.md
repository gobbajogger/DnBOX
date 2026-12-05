# Cumulative Pro source: LLVM, native Bluetooth and retained audio savings

**Newest retained test profile:** [three more measured gains and the completed one-minute comparisons](recovered-restack/README.md). Use its flags and matched settings together. The original measurements below remain pinned.

This is **one opt-in source integration**, built from the existing combined-good profile at `5a7e51f4e6ac4b167506d9c185f7b56c3d49912c`. It includes the exact oscillator shortcut, Room/Phaser dependency work reduction, and inline Room high-pass. The native backend replaces rather than coexists with the controller image. Both native Bluetooth and LLVM 23.1.6-2 are explicit diagnostics, not the supported default. There is also a separately selectable guarded Phaser variant now that it fits; its value on the merged build must be attributed by a paired test.

## One cumulative candidate and a fixed validation order

1. **Fit:** keep the full delay ring, same output/event semantics, correct code/data ownership, same ROM checks. Do not recover space by allowing execution of radio DMA memory.
2. **Boot:** no flash writes, strict independent DMA witness at idle, unchanged default boot policy.
3. **Live Bluetooth:** real emulated advertising, connection, GATT subscribe, inbound MIDI and link retirement, with a same-image radio-off control. A functional-emulator pass is not calibrated timing or physical RF evidence.
4. **Heavy audio:** same workload, notes/controls and strict independent witness; radio-off evidence is only a comparison and active radio must be qualified on the same calibrated timeline. Release requires both models and all agreed unlike/ARP cases at ≤10.809 ms, zero DMA failures, XRUN and guard, with no voice, tail, latency or quality changes. Never promote a lower peak alone while every refill still misses.

## Verified on the actual merged image

| Firmware | App bytes | Free app flash | Ordinary RAM allocated / max | Audio pool allocated / max |
| --- | ---: | ---: | ---: | ---: |
| Supported compiler + legacy Bluetooth, combined audio controls | 551,704 | 968 | 99,504 / 99,840 | 123,984 / 132,864 |
| LLVM + native Bluetooth + 4 KiB bus placement, combined audio controls | 548,892 | 3,780 | 95,524 / 99,840 | 123,728 / 132,864 |
| Same new-stack profile with guarded Phaser | 549,064 | 3,608 | 95,524 / 99,840 | 123,728 / 132,864 |

All numbers are link results, not peak memory or isolated compiler/backend savings. Native data ends at `0x01C04D34`; the real mix buses live in a distinct non-executable `0x01C05800..0x01C06800` 4 KiB bank, not copied. The delay ring remains exactly 158,400 bytes. The exact app package `e45e619174e6909a0f872a8b1eafd376d876b0243c13685bcc68fe99dfb7e95f` is pinned in [pins.json](pins.json); the decoded legacy controller block is erased. Full copied hot-code execution stays withheld until relocation/ownership are proven. The build derives the native map from the shared legacy map with exact anchor checks, and fails closed if a protected boundary is changed.

- **Strict idle, radio off:** booted, USB configured at 613 ms, 2.319 ms peak, **0/430** scored failures (432 witnessed), zero XRUN/guard, no NOR writes. Measured `s1_hot_delta=0`.
- **Same image, functional BLE model:** virtual peer connected, discovered and subscribed; 32/32 connection events received, Note On and Off reached production MIDI enqueue on BLE cable 1 (`64249919` / `00248918`), then peer disconnected cleanly. Non-silent audio 32,531/44,100 modeled frames. The gate-off control rendered 0/44,100, no air packets. Both reached the same explicit 650M-instruction limit. This is functional proof only.

**Measured increment now retained in the newest combined test profile:** [guarded Phaser and matched heavy-window results](heavy.md). With radio off it cuts another 0.200–0.204 ms compared with the LLVM/native-Bluetooth image, byte-identical PCM in those pairs, no missed-refill improvement.

Compared controls in `run-heavy.sh` use the same archived pack, per-order project and held input tape, and score independent DMA records. Never turn on the emulator radio fixture in the strict runner: it lacks the port of the active wireless device model. Hardware, central mode, bonded reconnect and two-peer concurrency are not qualified.

## Reproduce the opt-in source, not a package to install

- LLVM x86-64 asset `pi32v2-llvm-23.1.6-2-linux-x64.tar.xz` SHA-256 `b9aa6878a3e9863d54f7dea96ec5dd2e4f438b02a1503f7b042fa601bb5e4c22`, drop-in wrapper from `jvitkauskas/pi32v2-isa@058b89bb835d12b194a9f13f51ec153c1d6cc24b`, AC79 SDK V1.2.14. Use the vendor pinned include headers. Compile the exact deferred native radio object with the [existing licensed source recipe](../llvm-combined-pro/README.md) (ChoralRoot 47a2d804 and Felucca 1469240; do not redistribute their table here).
- The guarded diagnostic builder accepts the native object only through `DNBOX_NATIVE_RADIO_OBJECT` and matching explicit `DNBOX_NATIVE_RADIO_SHA256`; it requires the virtual-only flag, refuses a Nightly version and selects the generated native map only for Pro. The rest of the firmware follows the original legacy map absent the opt-in flag. Set the profile's flags from `native-good-flags.txt`, or use `native-phaser-flags.txt` as a separate test. Use the existing combined-good direct settings.
- For live BLE, apply the pinned [functional model patches](../llvm-combined-pro/reconnect-and-strict-off.md) to w0ts e068add1 and use the exact Pro virtual fixture authorization only in that isolated emulator. For timing use d4afcda plus the independent witness, no radio authorization. Heavy qualification still needs the two paths joined without altering the DMA clock or allowing writes to executable regions.

No packaged firmware, third-party radio blob, or default release settings in this checkpoint.

Next: [permanent-only SRAM layout and verified relocation budget](permanent-sram/README.md). Dry proof only; current combined image still runs the copied audio path from flash.
