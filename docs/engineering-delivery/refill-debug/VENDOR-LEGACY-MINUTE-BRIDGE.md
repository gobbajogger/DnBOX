# Vendor/legacy one-minute baseline bridge

Source `313404e9a8bc0fc3f62d8a0bd7da49c1cf2807d2`, Pro ELF `78d78c273765823e4708ab6aa0a609685f69da1f091dc0ecd9fb146296e5dbf8`, JieLi 20260730.1 / AC79 V1.2.14, unchanged legacy controller `a334208b51f62bc7231ebb76a6de0dfa260033d7f7316e5b92053c540bc1d984`, strict emulator `14427e2f11259b670a4807efa94317395871f14e11eeeefe3e763cafe2e5ed10`. The effective lean profile retains the Room and Phaser work; it omits the inactive route/ordered-commit diagnostic switches described in [the stock replay receipt](STOCK-SRAM-BOUNDARY.md). The sine-prescale define is nominal in this exact vendor image: its pinned source does not contain the historical pre-scaled segment overlay, and the byte-identical rebuilt ELF has `s1u_sin_table[257]`. Applying the historical full-table overlay would add 1,020 B of ordinary SRAM and fails the stock memory bound. This is the reproducible vendor/legacy comparison point, not a claim that every historical configuration is slower.

Original two project orientations, 256 confirmed MIDI messages, 4.5–64.5 s active window, twelve sounding S1 voices verified in readback, both drum kits and BREAKs; no third Chicago backend. Both executed the actual placed SRAM renderer with one DMA epoch, no resets or NOR writes.

| Pro order | Peak | Active independent failed refills | Firmware XRUNs | Guard |
|---|---:|---:|---:|---:|
| #867/#900 | 12.679 ms | 3,582/5,170 | 1,812 | 1 |
| #900/#867 | 12.652 ms | 2,563/5,170 | 1,297 | 1 |

Neither passes. Distinct historical wet and LLVM profiles are not substitute baselines.

## Held-attack tag screen

The isolated candidate ELF is `61e927941b140b97ce20e2d94066e5295bd7de22950087779b7b6303a20aa837`. It caches held attack drives in generic voices but preserves both per-sample thresholds, transition order and the prepared path. Focused differential (19 scenarios, 145 records), all 906 presets and 13 edited host cases were exact. Native fit: 1,928 B XIP free and 8,880 B usable pool, zero escapes in 6,846 decoded relative transfers, actual SRAM witness in all four short captures.

- #657/#900 and reverse, same 9.4 s tapes: peaks 13.735→13.558 and 13.913→13.759 ms; PCM byte-identical and failed refills unchanged at 23 and 24.
- Original #867/#900 and reverse, same 4.5–8.5 s active windows: forward 269→287 of 345 independent refills failed, reverse 292→241. No full-minute candidate claim. The shift in playback after earlier misses means individual moved failures are not automatically same-work regressions or recoveries. The forward aggregate worsened, so keep the unchanged prototype out of the integration baseline pending attribution.

No release sign-off, feature enable or runtime change.
