# Pro held #867/#900: the 808 prefix did not activate

Same one-minute stress tape, six sustained roots on each Synth One lane, wet effects, both kits and BREAK playback. Verified independent DMA and RAM digests; zero virtual flash erases/programs.

| Measurement | Pinned baseline | 808 peer-prefix v3 |
|---|---:|---:|
| Peak render | 12.817 ms | 12.763 ms |
| Active missed refills | 3,990 / 5,170 | 3,988 / 5,170 |
| Firmware XRUNs | 2,008 | 2,009 |
| Guard events | 1 | 1 |
| Four 15 s windows | 1,041 / 1,046 / 946 / 957 | 1,046 / 1,032 / 972 / 938 |

The terminal prefix timing marker is zero. It records nonzero elapsed time on the authored diagnostic when the route runs, and is not reset when a later job does not use it. There is no evidence the prefix ran in this held tape. The 54 µs peak change and tiny net miss change cannot be credited to shifted 808 work; the linked image and scheduling history differ. The +26 third-window misses merit matched-callback analysis, not a threshold change. Both captures miss the release gate and no variant is adopted.

Baseline report SHA-256 `a6544335c97b6b5a7550aab6033dda4d7f2a85c30f9dceb45d877dc7503cd9fb`; candidate `56beba1430b129fe44725211ed60b752e3b1b6c341fc1d1ed3f525dcf688e4f2`. Candidate DMA `638bd0dc44fc778b333b6a4ea9b113557e313dbe2844f094b2d7dbf405c21777`, RAM `1fa6a63566dbcde66f3ca3765808f19a914290bfb211b01d2bd015f2fcecf823`, guest NOR `53c23bb4e0abd01b00bbf1a25615ce1ede835ff65d8b55a24da6d07d1739f76e`. Exact tape SHA `76ad23e7a61bf438c0e39b177d47b533e961270308f8a65023850b928bf1b2be`. Same firmware ELF/package as authored peer-prefix v3; only guest project sector 0x9f000 differs relative to that authored fixture. An incomplete first run emitted no result and was not scored; these numbers are the complete retry.

Next: align early held callbacks with the already-pinned baseline handoff, recording the actual core assignment. Before changing admission conditions, measure whether the core-0 kit, Synth One, or dependent mixer is on the other side of the critical path. Keep the existing authored gain separate from the held case.
