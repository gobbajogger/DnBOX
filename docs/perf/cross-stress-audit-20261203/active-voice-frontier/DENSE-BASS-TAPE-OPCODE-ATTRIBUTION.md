# Stock dense tape: exact reached geometry and next candidates

Observer ran only on stock 8192 and emitted the first exact 7020-byte
capture per owner/palette at scroll viewport 16. It disclosed no
additional rendering branch and left the entire 24+24 baseline row files
identical (including first-frame full frame pixels, ordered actual LCD
transfers, and no rejections). All four raw logical tapes matched within
mode pairs; colors do differ across owners/themes. The exact old 8-byte
header parser validates that every command clip intersects its actual
69-row band and that records exhaust each interval without a gap.

| Captured order / logical band | Range | OY | RECT | BOX | TEXT |
| --- | ---: | ---: | ---: | ---: | ---: |
| first, lower band 1 | [0,2960) | 69 throughout | 154 | 48 | 2 |
| second, upper band 0 | [2960,7020) | 0 throughout | 221 | 64 | 0 |

All 112 BOX have exact shape width11, height5, radius2, no border.
Selected RECT families: 96 lock notches 3×2, 57 pitch guides 202×1,
60 full 13×5 ties, 12 13×4 clipped at the seam, 34 duplicated/partitioned
vertical rails (1×54 and 1×69). See measured widths/heights, x bounds and
owner/theme RGB565 counts in `actual-histogram.json`.

1. **Reject BOX-only as a 6 KiB cure.** Retain x/y and RGB565 in a compact
   opcode, infer strictly matched width/height/radius/border: 8 bytes saved
   on 112, but 7020 −896 +576=6700.
2. **Smallest generic-looking next experiment: fixed byte header plus
   special BOX11_5 only.** Plain 6-byte C header
   `u16 size; u8 kind, top, bottom; i8 oy`; always carry aligned byte size.
   It avoids bitfield operations and dynamic-payload length inference.
   The pinned source has cv_oy reset to 0 at cv_begin, cv_band assigned
   only actual 0 or BAND_H=69, and the scoped BREAK subtraction of 13
   restored. The actual dense scenes seek 0/69, but retain signed negative
   support and an explicit range guard. Do not move OY only to the
   scene without a mixed-OY fallback: BREAK has both normal and negative
   records within capture activity. Confirm ABI size/alignment. Expand
   canonical old header words (sign extend OY, original aligned size,
   unchanged clip, zero old reserve) and original BOX payload in the hash;
   retain identical pixels, ordering, atomic corruption rejection, and
   unchanged 576 B scratch. No replacement allocator/workspace required.
   Dense: 7020 −2×489 −8×112 +576=5722, predicted 422 B margin at 6144.
   Existing full 909 4790−2×223+576=4920 even without an 11×9 box opcode.
   This is projected on two known routes, not evidence all legal scenes
   fit. XIP is unmeasured for this simpler design; previous bitfield 6-byte
   compact variant overflowed by 624 B. Eliminate packing/dispatch and
   duplicated parsing, then link both; don't buy XIP by reducing reserves.
3. **Separate physical-band reuse is an informative bound, not a safe
   patch.** Worst band alone plus full DMA scratch would be
   4060+576=4636, other band 2960+576=3536. Today both are captured from
   one state lower-first, then upper/lower emitted while panel/input is
   live. Emitting before the other band is admitted risks mixed/partial
   frames on overflow or newly serviced input. Dry-run then re-render
   doubles painter work and can change live latches/animations unless
   every dependent state is snapshotted. Snapshots require extra RAM/XIP
   and their own behavioral contract; no zero-cost band reuse assumed.
4. **No smaller unmodified stock cap yet.** 7680 would leave only 84 B
   on the reached scene and no verified broad envelope. Keep 8192 stock.

Release still needs full LCD behavior/capacity scope and native timing or
fit checks. None of these compression/reuse hypotheses was implemented.
