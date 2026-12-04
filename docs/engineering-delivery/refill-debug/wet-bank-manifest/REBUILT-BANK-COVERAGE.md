# Verified full-load stock bank coverage on the rebuilt strict emulator

This is discovery, not a one-minute or hardware release pass. Corrected runner SHA-256 `673ae8f6264f9d69b9b60994ed51a9a55cb48640b722b1e0e01798d9ce079f7e`. Count a preset only when the same unlike pair has fully wet, six-voice-per-lane heavy-load evidence before guard in both Bass positions on that board.

| Board | Distinct presets | Both-order unlike pairs |
|---|---:|---|
| Pro | 13 of 906 | 17/346, 111/810, 317/649, 317/891, 330/722, 419/826, 715/859 |
| Elite | 10 of 906 | 111/810, 317/891, 330/722, 419/826, 715/859 |

The both-order stock #715/#859 replays match fixture, tape and musical frame 185344 across Pro and Elite. Both drums and BREAK were active. Render peak and independent failures are measured separately; none of these runs passes.

| Bass A/B | Pro peak / missed | Elite peak / missed |
|---|---:|---:|
| #715/#859 | 13.743 ms / 309 | 13.745 ms / 309 |
| #859/#715 | 13.201 ms / 259 | 13.196 ms / 261 |

Elite raw-witness receipts: [#715/#859](proof-bank-rebuilt-elite-715-859.json), [#859/#715](proof-bank-rebuilt-elite-859-715.json). The [whole-bank replay plan](README.md) enumerates all catalog IDs, but a planned replay or a host render-parity check does not count as native timing coverage.


## Elite #330/#722 coverage

Both new Elite captures verified six effective voices per lane and real Delay/Room returns before guard at musical frame 185344, with both drums and BREAK active. Peaks were 13.415 ms (#330/#722) and 13.402 ms (#722/#330); both had 309 independently missed refills and 155 firmware late refills with guard active. [Forward receipt](proof-bank-rebuilt-elite-330-722.json) · [Reverse receipt](proof-bank-rebuilt-elite-722-330.json).

The existing Pro rows cover the same preset placements, but their same-timestamp MIDI injection order is opposite to these Elite runs. Both independently count for discovery. The numbers are not a controlled cross-board comparison for this pair.
