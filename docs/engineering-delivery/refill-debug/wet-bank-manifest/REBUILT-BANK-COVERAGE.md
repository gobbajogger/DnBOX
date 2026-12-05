# Verified full-load stock bank coverage on the rebuilt strict emulator

This is discovery, not a one-minute or hardware release pass. Corrected runner SHA-256 `673ae8f6264f9d69b9b60994ed51a9a55cb48640b722b1e0e01798d9ce079f7e`. Count a preset only when the same unlike pair has fully wet, six-voice-per-lane heavy-load evidence before guard in both Bass positions on that board.

| Board | Distinct presets | Both-order unlike pairs |
|---|---:|---|
| Pro | 15 of 906 | 17/346, 111/810, 317/649, 317/891, 330/722, 419/826, 637/863, 715/859 |
| Elite | 14 of 906 | 17/346, 111/810, 317/891, 330/722, 419/826, 637/863, 715/859 |

The both-order stock #715/#859 replays match fixture, tape and musical frame 185344 across Pro and Elite. Both drums and BREAK were active. Render peak and independent failures are measured separately; none of these runs passes.

| Bass A/B | Pro peak / missed | Elite peak / missed |
|---|---:|---:|
| #715/#859 | 13.743 ms / 309 | 13.745 ms / 309 |
| #859/#715 | 13.201 ms / 259 | 13.196 ms / 261 |

Elite raw-witness receipts: [#715/#859](proof-bank-rebuilt-elite-715-859.json), [#859/#715](proof-bank-rebuilt-elite-859-715.json). The [whole-bank replay plan](README.md) enumerates all catalog IDs, but a planned replay or a host render-parity check does not count as native timing coverage.


## Elite #330/#722 coverage

Both new Elite captures verified six effective voices per lane and real Delay/Room returns before guard at musical frame 185344, with both drums and BREAK active. Peaks were 13.415 ms (#330/#722) and 13.402 ms (#722/#330); both had 309 independently missed refills and 155 firmware late refills with guard active. [Forward receipt](proof-bank-rebuilt-elite-330-722.json) · [Reverse receipt](proof-bank-rebuilt-elite-722-330.json).

The existing Pro rows cover the same preset placements, but their same-timestamp MIDI injection order is opposite to these Elite runs. Both independently count for discovery. The numbers are not a controlled cross-board comparison for this pair.


## Matched Pro and Elite #17/#346

Both boards used the same fixture hashes and timestamped input tape within each placement. Both show actual full wet at frame 185344 before guard. All still activated guard and missed refills.

| Bass A/B | Pro peak / independent misses | Elite peak / independent misses |
|---|---:|---:|
| #17/#346 | 12.669 ms / 187 | 12.682 ms / 186 |
| #346/#17 | 12.471 ms / 213 | 12.489 ms / 219 |

Elite receipts: [forward](proof-bank-rebuilt-elite-17-346.json) · [reverse](proof-bank-rebuilt-elite-346-17.json).

## Matched Pro and Elite #863/#637

Both orderings reached actual wet six-voice-per-lane load at frame 184832 before guard. The standard drums and BREAK arrangement was active. Project and input tape hashes match within each placement across boards. All runs subsequently activated guard and missed refills.

| Bass A/B | Pro peak / independent misses | Elite peak / independent misses |
|---|---:|---:|
| #863/#637 | 13.042 ms / 297 | 13.042 ms / 298 |
| #637/#863 | 12.503 ms / 254 | 12.504 ms / 254 |

[Pro forward](proof-bank-rebuilt-pro-863-637.json) · [Pro reverse](proof-bank-rebuilt-pro-637-863.json) · [Elite forward](proof-bank-rebuilt-elite-863-637.json) · [Elite reverse](proof-bank-rebuilt-elite-637-863.json).
