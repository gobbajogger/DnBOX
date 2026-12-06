# Pro held lane-epoch result

> **Fixture correction:** The first two comparisons omitted the baseline's Bluetooth-controller image in the candidate package. They are historical whole-fixture results, not comparable oscillator timings. The corrected packed comparison below still fails.

The direct held test compares the wet parent against the size-neutral lane-epoch diagnostic from a2b9270. Both use the same one-minute #867 A / #900 B MIDI tape, six roots per lane, both drum kits and five BREAK loops. The strict replay and an independent score of the full DMA witness completed, with zero emulator NOR erases/programs. Neither firmware image is release-qualified.

| | Wet parent | Lane epoch |
|---|---:|---:|
| Worst render | 12.346 ms | 13.774 ms |
| Active independent DMA misses (of 5,170) | 2,221 | 5,170 |
| Firmware XRUNs | 1,127 | 2,589 |
| Guard events | 1 | 1 |
| Active misses by 15-second window | 549 / 569 / 536 / 567 | 1,293 / 1,292 / 1,293 / 1,292 |

The candidate loses this whole-system A/B and remains unapplied. The candidate USB configuration also moved 847 to 591 ms and DMA arm moved 712.660 to 454.466 ms. Same input tape does not imply the exact same start phase or completed musical callback. Do not equate physical edge numbers or attribute all misses to the new oscillator body's CPU cost. On the unchanged first 4 s of the active tape alone, wet vs lane epoch independently missed 162 vs 345 of 345 refills, so a short identical prefix exposes this regression. Use that prefix to screen follow-ups; it does not replace full release qualification.

The separate packed route/active-mask follow-up still has bit-exact bank and live-edit host results and changes only the Synth One object. It links with 600 B XIP free vs 440 B first lane epoch, and 688 B pool reserve margin unchanged. This is native fit only, not a timing gain. It keeps the packed-tag gate needed for the untagged waveform fallback.

Pins:
- Wet ELF d637d50f3ac8df02788968c06128be635dc475ec8da23e1fe67d9915c807d926; result ffeec411ffd73ac663854d1425b234a0ec99847f4d87cda8e23cf6771762290a.
- Lane epoch ELF 6302a754bcb06570d0d3874eadbe59397df4a649cc04f9dd542fcfeefb11c0c7; result bbbfcf9d5a7bcb59c03ac1b32d0f6f7a8901f15c124ca67c48c58bd43a326830; DMA b8b998b5107024aa7fb9f4b3a489db36bdb159ed35f0a4647866937c11ba8d6f; RAM fd71a57080dedd387d429c7924dabc258e7a323153bea2f5064db7b010984072.
- Packed follow-up ELF 83b8736169c7e4980a48d2944c59110899ef919b3f842ce03c548416d8f56f71; virtual NOR 741294b9027b555ba431bd173ed17931381a5aa3ffd4c4fd702bb5467414f9ae.

## Packed prefix result

The packed follow-up independently missed 345/345 in the unchanged first 4 s of the active tape; wet parent 162/345, first lane epoch 345/345. Its peak through 8.6 s guest time was 13.733 ms, already worse than the wet parent's entire-minute maximum of 12.346 ms, with 180 XRUNs and one guard event through the short capture. It boots on the same early branch as the first lane epoch (USB configured at 591 ms; DMA arm 454.481 ms). The short run was stopped at 8.6 s guest time to retire the final scheduled USB packet while retaining the same open active-window end, 8.5 s. Another full minute is not warranted for this build. Packed report 25b1c1f0a117ec9f40f41311b98e49c9d4d2c0d41f4b619e6b9ed66716f63730; DMA 4d355316a0b3965061d08fb2c5fabd58fde4fb8051fc666672c8ce85fd6c606f.

## Controller-matched packed prefix

The wet package embeds a 61,552-byte controller image (SHA-256 a334208b51f62bc7231ebb76a6de0dfa260033d7f7316e5b92053c540bc1d984). The previous trial packages had an empty controller block. Added the exact same controller image to the packed candidate; the candidate ELF is unchanged, and the loader, XDATA, DNR3, project and sample data remain pinned. Guest USB configuration returned from 591 ms to 847 ms (wet: 847 ms); PLAY returned from 3,569 to 3,560 ms (wet: 3,560 ms). DMA arm 712.669667 ms vs wet 712.659713 ms, 9.954 µs apart. This controls the proven boot difference, not every possible logical callback difference.

Same 345 deadlines in the first 4 s of the active tape: **wet 162 misses, packed without the image 345, packed with the matching image 324**. Packed with matching image peaked at 12.939 ms by 8.6 s, already beyond the wet entire-minute maximum of 12.346 ms. 168 XRUNs and guard 1 through its short capture. Exact USB tape and independent DMA scoring verification completed. No full rerun, promote or release for this candidate.

Matched package SHA-256 717a890dcbed75e78fc16075f64a7a6a6c70e64a5028b1e90a592ebea0709617; virtual NOR 54bf5d57325dc2f8a3e0a5fbc143eb59bddd824d63159dd704e5e4fe5765ce5d; result 177f31b323528c77c2440d4039f6c43e32fe50bf72429406301f63ae6a537a83; DMA 1176647a4a958028bedf938067c4ad94073f2094910affb3d84cc94db9669108.
