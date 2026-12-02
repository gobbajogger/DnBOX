# Extended Synth One waveform replay

Firmware under test: `a93f62c58b71a9e02f04b48581ad7d557163c7d5`.
Same pinned 360 MHz strict emulator and DMA witness as
[the short comparison](shared-waveform-decode.md). No source/build flags
changed for the release-configuration tests below.

| Presets, voice count, length, phase | Board | Peak block | DMA edges | Failed edges / xruns | Guard |
| --- | --- | ---: | ---: | ---: | ---: |
| 607 + 518, 12, 24 s, +5 ms | Elite | 11,583 µs | 2,004 | 0 / 0 | 1 |
| 607 + 518, 12, 24 s, +5 ms | Pro | 11,595 µs | 2,004 | 0 / 0 | 1 |
| 518 + 607, 12, 8.5 s, 0 ms | Elite | 11,343 µs | 668 | 0 / 0 | 1 |
| 518 + 607, 12, 8.5 s, 0 ms | Pro | 11,347 µs | 668 | 0 / 0 | 1 |
| 867 + 460, six, 24 s, +5 ms | Elite | 11,258 µs | 2,005 | 0 / 0 | 1 |
| 867 + 460, six, 24 s, +5 ms | Pro | 11,267 µs | 2,005 | 0 / 0 | 1 |

The models' PCM matches for each replay. Both still display 7% settled
idle, 931 µs latest service, with exact idle PCM compared to the base.

## Why the guard is still necessary

A separate **diagnostic-only** test locked out the adaptive guard at boot
and prevented re-enabling it. Both variants had `guard=0`. It compared
the compact profile without shared decoding to the same compact profile
with shared decoding under 867 + 460, six voices, Elite, phase 0:

| Guard-off variant | Peak | Bad DMA edges | Firmware xruns |
| --- | ---: | ---: | ---: |
| Without shared decoding | 11,755 µs | 8 | 4 |
| With shared decoding | 11,618 µs | 2 | 1 |

The first 211,456 DAC frames matched bit for bit up to the first failed
baseline refill. The earlier guard-on mismatch started at frame 164,817
and is absent from the valid guard-off prefix. This isolates the early
difference to the load-sensitive path, not oscillator math. The guard-off
images are not candidates and must not be published.

Moving an entire 808 job in the paired planner was rejected because it
reconfigured DMA mid-replay. Outlining generic control edge work did not
improve the peak (11,334 → 11,337 µs with identical short 12-voice PCM).
Overlapping the 808 prefix on paired both-kits masks left the short
Elite peak unchanged (11,334 µs) with the same PCM. It was not kept.
The pulse/saw middle-region shortcut kept short PCM and lowered that peak
by 43 µs, but still tripped the guard. Both remain out of the checkpoint.
The worst normal-configuration replay remains under the physical refill
period but above the tighter target. No hardware test or publication.
