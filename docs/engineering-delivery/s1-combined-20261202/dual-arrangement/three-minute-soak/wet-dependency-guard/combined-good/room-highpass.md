# Retained from the archive audit: exact inline Room high-pass

The earlier `room-inline-hp.patch` is now carried into the actual integrated `s1c.c`, below the existing optional room-span guard. The latest accumulated Pro diagnostic profile is **`good-flags.txt`**. Default firmware settings are unchanged. This simply inlines the existing ordered high-pass recurrence; no Room/tail cut, buffering, added latency or altered guard. The new profile removes six stale flags whose implementations are absent or alternatives; it does not pretend their savings are active. The historic `band-flags.txt` remains frozen for reproducing the earlier two-change test.

| Matched Pro 8.5 s held pair | Prior combined | Combined + Room HP inline | Additional time saved |
| --- | ---: | ---: | ---: |
| #867/#900 | 13.919 ms | 13.832 ms | 87 µs |
| #900/#867 | 13.907 ms | 13.824 ms | 83 µs |

All captured audio bytes are still identical, with the same 352/671 independent DMA failed IDs, 176 XRUN and one guard in each order. The new variant shifts the DMA arm −32,154 eighth-cycle ticks (~11.16 µs) relative to the prior combined image, so this is an end-to-end increment, not a fully isolated PCM callback attribution. The host full 906 bank and 14 directed edits remain bit-for-bit equal to stock for PCM and dynamic engine state. Production release remains unqualified. The separate ongoing one-minute test uses the earlier two-change build, not this new Room high-pass.

Native Pro image **551,704 bytes**, **968 app bytes free**, ordinary RAM 99,504 bytes and audio pool 123,984 bytes unchanged. The regenerated app with only the final integrated Room code and cleaned profile matches the measured scratch Room variant except the 4-byte embedded DNR3 build link ID. The Phaser-guard experiment remains unapplied: guarded Phaser alone or together with the inline Room code fails hard copied-SRAM/delay bounds on this baseline. No guards or limits changed to get a link.

See `short-roomonly-*.json` for direct baseline comparisons; the prior [combined summary](README.md) contains the adjacent oscillator/effects controls. The [archive inventory](inventory/README.md) explains the distinction between already-integrated, redundant, and blocked candidates.
