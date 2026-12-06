# The original two changes together on the one-minute stress tape

This verifies the **two-change** combined profile in draft commit `bc9cfa64671a543b8e415478762e175d4847b94f`, before the later [inline Room high-pass restore](room-highpass.md). The latest profile therefore has an additional exact short-run improvement, but this is not its one-minute qualification.

Strict calibrated Pro, #867/#900, 4.500–64.500 s active window, exact archived 256 MIDI events with later pitch, modulation, damper and retriggers, same virtual NOR project data, same loader and legacy controller, same pack and full arrangement. The terminal bend/damper bytes matched in each replay. All ELF hashes, input tape, independently scored DMA, RAM and NOR hashes are in `minute-summary.json`. Zero virtual flash writes.

| Build | Peak | Bad active refills | Firmware XRUNs | Guard |
| --- | ---: | ---: | ---: | ---: |
| Stock | 15.238 ms | 5,170 / 5,170 | 2,589 | 1 |
| Oscillator only | 14.110 ms | 5,170 / 5,170 | 2,589 | 1 |
| Oscillator + Room/Phaser dependencies | **13.930 ms** | 5,170 / 5,170 | 2,589 | 1 |

The oscillator brings the first 1.128 ms, and the dependency change saves a further 0.180 ms on this long tape; combined whole-system peak is **1.308 ms lower** than stock. That argues for carrying both in the integrated diagnostic profile. Neither is sufficient to move the independent missed-refill count in this heavily saturated case. All four 15-second windows remain saturated. The release gap is still 3.121 ms for this minute profile. Different exact DMA arm phases (the stack arms 65,367 eighth-cycle ticks / 22.70 µs later than oscillator-only) do not support claiming a per-edge causal timing gain. The three timed PCM digests differ; the host exact state/PCM and short paired renders are the sound-preservation evidence, not this impaired minute PCM.

For the next meaningful performance change, use the [latest stacked diagnostic source and good-flags](room-highpass.md) as the comparator. Confirm newly affected logical callbacks and the timed work actually removed, then repeat both unlike orders, Elite/Pro and authored ARP before any release decision. Keep the 10.809 ms, zero independent misses/firmware XRUN/guard, sound and latency gates intact.

Reproduce with `run-minute.sh` and `score-minute.py` from the [combined profile](README.md), running stock, oscillator-only and both with the pinned exact project and `performance-60` plan. Then run `minute-summary.py` against the three output JSONs and stage receipts. No hardware writes or production changes.
