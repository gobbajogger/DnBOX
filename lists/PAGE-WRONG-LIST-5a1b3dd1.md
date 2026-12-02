# PAGE-WRONG list of 5a1b3dd1

One look of used firmware pages and the SMC popup of HEAD 5a1b3dd1, at 240×240, dark and light where the page has both. `/workspace/fw-ux` at 5a1b3dd1, ui.c of the look `2eda712150cfca09105c4b772f9d3d056f6937b2`.

Used S1C SuperJ6 RANGE at 4 of that ui.c, captured this sitting from `/workspace/fw-ux` with `X0X_S1C=1 X0X_SYNTHONE_PATCH=1`, puts FONT_T `4 OCT` with a gap after the last stair, dark and light. It reads. The overlapping FONT_B `4` was on a capture that is not this ui.c. It is not on this list.

## Does not comply

1. **BREAK SEQ page 0 (SEQUENCE) help.** Dark and light, every help button of that page. The page’s P1 SEQUENCE box has RATE `1/16` and `A SLICES 8` / `B SLICES 8`. Help of that page keeps only RATE `1/16`. The A/B SLICES of that box are gone. 909 SEQ help and 808 SEQ help keep LENGTH+RATE of that page’s box. Chicago SEQ and Miami SEQ help keep LENGTH, RATE, DIRECTION, TRANSPOSE of that page’s box. BREAK SEQ GROOVE help and RETRIG help keep the full row of that page’s box. BREAK loops help keeps LOOP A / LOOP B / B CHANCE / PITCH. Do not mark the under-box VELOCITY meter: 909 SEQ help and the other SEQ helps also omit it. Do not restyle GROOVE, RETRIG, or the other SEQ helps that already keep their box.
