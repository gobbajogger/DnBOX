# Pre-scaled sine table trial on the exact all-in SRAM incumbent

[The current peak-profile](../README.md) shows that the final Bass B + 808 worker is already late before final mix and effects. The voice entry on both cores is generic, with oscillator/FM work prominent. This trial changes only the sine interpolation data path, not phase, voice count, effects, timing limits, or release configuration.

The original 257-float expanded table is replaced (only under `DNBOX_DIAG_S1_SINE_PRESCALE`) with aligned 256 pairs of original base and pre-scaled rounded slope. The unchanged MAC uses the exact low 24-bit integer. The quarter table's 65 binary32 words match the historical exhaustive 2^32-phase certificate, and both actual host builds match PCM and state digests over 906 presets plus 14 controls. The original signed zeros are preserved. No new flash table or change to the pool or the Delay arena.

Full sealed build under the unchanged firmware checks: 551,968 app bytes, 704 spare (+132), ordinary SRAM 96,480/99,840 (+1,024 B with alignment); audio pool and full 158,400-byte Delay remain unchanged. Exact ELF `396cae00b9dcd6efd3e53d2e704149574acd77938a8e8ca158b9f76ca6d88fd5`; emulator package `b1329269e27f72b03a3eefa47827098564db4abd198bd6c87085f30f1a21390f`. Sealed protected copy 38,024 B, idle 0/427 independent failures and verified exact SRAM, no execution lease. Packages are not redistributed.

| Strict 8.5 s Pro held control | Peak before → after | Failed edges before → after | XRUNs before → after | Guard |
| --- | ---: | ---: | ---: | --- |
| #867/#900 | 13.091 → 12.972 ms | 343 → 332 | 172 → 167 | 1 → 1 |
| #900/#867 | 13.017 → 12.899 ms | 342 → 331 | 172 → 166 | 1 → 1 |

Active ending bytes confirm the entire sealed SRAM copy in both. These are aggregate captured improvement and not short-capture PCM parity: both held tests are already impaired and arm/placement may shift. The separate one-minute A/B against the previously retained all-in image is below. No physical device writes and no calibrated radio-on or production qualification.

Reproduction: apply [prescale.patch](prescale.patch) to the exact all-in source and use the exact matched compiler and [new flags](slope-flags.txt). Recompute the blank and populated link tables as in the [all-in procedure](../../README.md), keeping the previous strong marker file only if `domains.py --check` passes independently on the new blank. Do not copy relocation byte constants between images.

## Full minute and clean control

| Strict Pro, same full arrangement | Peak before → after | Failed edges / 5,170 before → after | XRUNs before → after | Guard |
| --- | ---: | ---: | ---: | --- |
| #867/#900 | 13.147 → 13.049 ms | 5,018 → 4,918 | 2,515 → 2,469 | 1 → 1 |
| #900/#867 | 12.947 → 12.787 ms | 5,003 → 4,632 | 2,520 → 2,340 | 1 → 1 |

Matched against [the sealed all-in baseline](../../minute-a-b.json): same 256 MIDI events, tape SHA and terminal performance controls. Every 15-second bin improved in both orders. End-of-run independent RAM receipts validate the exact protected copy and no Delay lease. These are aggregate results, not same-callback causality or heavy audio parity. Both remain above 10.809 ms and independently fail DMA and guard gates.

[Clean #900 + Chicago control](clean.json) improved 10.301 → 10.228 ms with zero missed refills out of 687, XRUNs and guard in both builds. PCM was byte-identical to [the all-in clean control](../../clean.json). Retain as the current opt-in Pro emulator incumbent; no default/toolchain qualification or hardware writes. The [plain waveform lookup](../parametric-shapes/README.md) was not combined.
