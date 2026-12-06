# Completed all-in Pro timing tests

One cumulative opt-in Pro image ran the same strict 360 MHz radio-off one-minute heavy tape as the prior stack, in both unlike preset orders, with both kits, BREAKs, full effects and 12 held/retriggered inputs. All four new runs completed their full intended windows; the independent DMA parser verified every edge and virtual NOR was unchanged. All-in also retained the entire expected patched SRAM copy byte for byte after both heavy runs and never enabled the Delay lease.

| Pair | Prior retained stack | Both shortcuts, still XIP | Both shortcuts + hot SRAM | Active refills missed through the three builds |
| --- | ---: | ---: | ---: | --- |
| #867/#900 | 13.588 ms | 13.507 ms | **13.147 ms** | 5,158 → 5,135 → **5,018** / 5,170 |
| #900/#867 | 13.422 ms | 13.288 ms | **12.947 ms** | 5,170 → 5,169 → **5,003** / 5,170 |

XRUNs through the same ladder: 2,584 → 2,576 → 2,515 and 2,589 → 2,588 → 2,520. Overload guard still activates once in all rows. Same project per order, tape, pack, loader and controller state (erased). Boot DMA arms moved by −24,126 ticks before SRAM and +866,143 ticks with the SRAM image versus its new XIP control. Do not equate aggregate recovered physical edges with evidence about each logical callback. Full before/after, input hashes, scores, timing and post-run copy receipts: [minute-a-b.json](minute-a-b.json).

**One lighter scene passes:** #900 + Chicago, same control project and full enabled effects, 11.232 → **10.301 ms**, zero XRUN and 0/687 missed refills in both; guard 1 → 0. DAC streams differ beginning at half 340, so this is not a native byte-parity claim across altered guard/boot timing. The 906 + 14 exact host and 24,576 exact reverb checks are retained. The full 12-voice rows remain 2.138–2.338 ms above the 10.809 ms target and are not release passes. Radio-on calibrated timing, Elite, and the direct live knob-edit matrix remain open.

Separately, a [previously unlinked oscillator experiment](fit-retry/README.md) now passes blank link and host parity with 468 bytes free, not built into this timed image. Its relative historically regressed, so the new fit result is not a speed claim or reason to enable it automatically. Separately tested on top of this all-in image, it subsequently linked and booted but worsened both short heavy orders. It was not retained.
