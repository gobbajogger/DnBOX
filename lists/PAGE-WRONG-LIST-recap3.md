# PAGE-WRONG list — recap3 (one look, full set, dark + light)

Capture: /dev/shm/fwux-recap3 (walk-dark 1537, walk-light 1537, rest_light 90, look2 63, smc 66, hdr 3, brk 16, brk-light 16, seqhelp 70, ck 18, clip 5, clip-grid 5).
All of these were opened on 95 contact sheets. Every digit below was checked on a 2x/4x NEAREST crop.

## List

1. HOME with the knob readout (look2 readout-home-tempo, dark): the PATTERNS grid panel is cut square by the readout clear line. It is the only overlay page in the capture where a partial panel is left above the box.
   - Pixel evidence (panel fill (16,24,24), background (0,8,8)):
     - Overlay frame: the panel starts at x3:y47, x4:y44, x5:y43, x120:y40, x236:y47, so the top corners are rounded. It ends at y88 at every x (x3, x4, x5, x120 and x236 all end at y88). There is no bottom corner rounding and no bottom edge. y89 onward is (0,8,8).
     - The 808 cells end at y87, so 1 px of panel is left under them.
     - The same panel on the normal HOME page (walk-dark view-00-part-00-voice-00-page-00) ends at x3:y144, x4:y147, x5:y148, x236:y144. That is a rounded bottom that mirrors the top.
   - Next to the same overlay on other pages: FX (readout-fx-k1/k2) leaves whole CHICAGO pill rows. 909 SEQ (seq-k1) leaves whole grid rows with no enclosing panel. PERF (perf-k1) leaves the whole "909 0.0% 808 0.0%" text row. SONG (song-k1) is unchanged.
   - Only HOME leaves a half-drawn container. That is Q2 (element complete) and Q7 (same overlay, same treatment across pages).
   - No glyph is cut. The fix is only that the panel above the box closes, with its bottom edge or rounding, the same as the page's own panel. The rows already read, so the layout stays as it is.
   - The same pattern is claimed on the BREAK GEN slice panel and the drum MIX fader panel. Those overlay states are not in the capture, so they are not marked here (see "not openable" in the report).

(Nothing else does not comply in this look.)

## Implementer notes (recap3 pass, still uncommitted on 6f0cd654)
- 1 (HOME PATTERNS panel): fixed. Under the readout the panel is drawn 49 rows (screen y40..88) instead of 112, so it closes with the page's own r8 rounding one row under the 808 cells. Rows and cells are untouched. Dark and light.
- A5 (same kind, from recap2 A4): BREAK GEN slice panel. The readout's clear now starts at screen y95 and the panel gets a rounded foot (edge ring, face, bottom edge) at y94, the same r8 night_panel look as its page. The slice numbers above stay whole.
- A6 (drum MIX fader panel): left as is. The fader tracks, caps and the selected-strip highlight run down behind the box, so the panel is covered by the box, not cut off above it. Closing it above the box would cut those elements. The clear starts at the box top.
- A7 (found while painting the not-in-look2 states, same kind as recap2 mark 1): 303 SEQ (Miami, Chicago). The roll's note label "A1" sits under the box, and its first letter "A" stayed visible at x0..5 beside the box. A label the box covers is no longer drawn.
- Checked and unchanged: FX pills, SONG rows, PERF text, 909/808 SEQ grid rows, HOME LIVE panels, MIX strips, MASTER, WAVE, 303 GEN, 303 roll. Each leaves only whole elements, or a picture that runs behind the box.
- Used states painted (not the full recapture): /dev/shm/fwux-readout3 (also reachable as impl-check/after3), made by impl-check/src/paint-readout.c.
