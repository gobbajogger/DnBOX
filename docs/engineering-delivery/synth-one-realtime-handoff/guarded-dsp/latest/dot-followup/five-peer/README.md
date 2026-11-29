# Move five voices to the peer without packing or shortening the delay
Same pre-release original-delay source: `1c6f0ed9` plus `latest/exact-pool/stock-delay-five.patch` from checkpoint `064728b6`. Held and packed-delay results are separate. Here the sole Pro build flag difference is `DNBOX_DIAG_SPLIT_LOWER=1` in the candidate (default: 2), which changes compile-time voice placement and binary layout. Settings are in this folder. Keep the default live-ARP project when staging (no `--six-held`), real controller bytes for each model and the fixed-tail diagnostic flags. All runs: strict clock 360 MHz, 8 s, phase shift 0 and fdd1504d fallback runner without a DMA-write witness.

| Model | Main + peer | Peak | Firmware XRUN | Nonzero repeated same-bank halves |
|---|---:|---:|---:|---:|
| Pro | 2 + 4 | 16,106 µs | 122 | 121 |
| Pro | 1 + 5 | 15,461 µs | 119 | 118 |
| Elite | 1 + 5 | 15,480 µs | 119 | 118 |

The matching Pro input hashes and terminal root sets agree. Runtime observations: both eleven-row drum kits, load verified, six held/firing arp roots reported by the arp, delay and Room on, same project/control/MIDI/BREAK. The separate instantaneous terminal gated voice snapshot showed five roots on both Pro shots. Per-frame consumed voice work has not been proven equal. Both linked at 584 B above the 8 KiB pool reserve; available XIP 2,452 B Elite and 2,464 B Pro with 1+5. The 1+5 Pro result is 645 µs faster than this matched build control but not faster than the less expansive original-delay layout screened at 15,375 µs / 116 firmware XRUN. Do not promote. Both still fail 10,809 µs, even before requirement for independent zero refills and normal guard verification.
