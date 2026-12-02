# PAGE-WRONG list — recap2 (HEAD 6f0cd654 + uncommitted ui.c / ui_break_layout_controls.h fix)

Capture: /workspace/fw-ux-runs/fix-onego/recap2 -> /dev/shm/fwux-recap2 (recap.log ALLDONE, all rc=0).
One look, all pages, in one sitting: walk-dark 1537 + walk-light 1537 (home/views, engine pages, edge-0/edge-1,
every list row, every help 1..14), rest_light 90, look2 63, smc 66, hdr 3, brk 16, brk-light 16, seqhelp 70,
ck 18, clip 5, clip-grid 5. Nothing could not be opened.

Items 1–15 of PAGE-WRONG-LIST-6f0cd654.md: all fixed on page and help, dark and light.
Pixel diff against recap shows changes only inside the item regions; nothing else was restyled.

The pages are NOT done: this list has 3 marks. All three were already in 6f0cd654/recap (the diff against recap is empty for them).

## 1. Knob readout overlay cuts the page text under it at its edges (look2 readout-*)
Questions 2, 4, 7. Same kind as the confirm modal and SMC popups, which clear their band or the whole screen.
- readout-perf-k1: box border x≈9..231, y=103..152.
  - Left of the box, x≈4..8, slivers of the first letters of the BREAK, MIAMI and MASTER rows show (a "B" stem and two "M" stems).
  - "GUARD 0X" right below the box (y≈152..158) loses its top half under the box's bottom border, and the rounded corner sits over the "X".
- readout-home-tempo: the HOME grid's BREAK row is cut at its top edge by the box.
- readout-fx-k1 / -k2: the MIAMI send row is cut by the box top.
- readout-glo-k1 / readout-seq-k1: the step-grid cells stay visible as slices at x≈232..240, right of the box.
- Expected: the overlay clears a full-width band, or a clean margin, so no partial glyphs or sliced cells are left around it.
  (The PERF-diagnostic protection covers the PERF page content, not this overlay.)

## 2. BREAK SEQ list footer drops A/B SLICES that the page and helps show (walk list-view-08-part-04-*, dark and light)
Question 1/7: the same P1 SEQUENCE panel shows different content.
- view-08-part-04 page panel: RATE ticks + 1/16 + "A SLICES 8  B SLICES 8". Its bright pixels in y176..200 span x15..168.
- help 1..14 (after item 4): the same slices at the same offset.
- list-view-08-part-04 row-00..12 footer: only RATE + 1/16. Its bright pixels in y176..215 span x13..44, and x45..236 is empty panel.
- The other parts' list footers match their pages: 909/808 LENGTH+RATE; Miami and Chicago LENGTH RATE DIRECTION TRANSPOSE.
- Since recap, only the RATE glyph changed here (item 5; diff bbox 12,189,49,204).

## 3. look2 readout-glo-k1: the header page title is blank
- Header y0..18: P1, the stop square, 125 and the battery are drawn, but there is no page title at the left (x2..60 is plain header fill (16,24,24)).
- The same grid page with a page knob (readout-seq-k1) shows "909 SEQ" there.
- This may be a blink phase or a fixture state of the global readout. Flag it to confirm; it is not a restyle request.

## Implementer amendments (recap2 pass, still uncommitted on 6f0cd654)
- A1 (same kind as mark 1, found while fixing it, also fixed): the readout also sliced text on pages outside look2.
  - TB-3PO GEN / SEQ (Miami, Chicago): the "A MIN  SEED 03B0" caption under the roll was cut by the box's bottom border.
  - BREAK GEN: the "A 909 GR / B 909 FL" names and the "A 1-8 / 8 ... EDIT A 8 / MORE" lines were cut around the box.
  - Fix: the same clear as mark 1. On the 303 pages the clear starts at the caption line, so the roll picture stays around the box as before. On BREAK GEN it starts below the slice numbers, so that row stays whole.
- A2 (a limit of mark 1's fix, not a new defect): one full-band clear would cut the rows that straddle the band edge at screen y88/89.
  - Those rows are FX CHICAGO, the drum step grid, the BREAK GEN slice numbers and the 303 roll.
  - So the clear starts per page, at the first page row the top band does not reach: FX below CHICAGO, drum grid at row 7, BREAK below the numbers, and 303 at the caption.
    PERF clears below its first stage row (909 / 808, wholly above the box). MIX strips clear below the strip names. A drum MIX page clears from the box top, so the fader bank stays above it.
    HOME, SONG, MASTER and WAVE clear from the band top.
  - A clear that started at the band top would have hidden whole rows above the box: the PERF 909/808 row and the MIX names. Hiding them is not a fix, so they stay.
- A3 (mark 3 evidence): readout-glo-k1 is a fixture state, not a drawn device state.
  - The header title for V_GLO is list_title, which only open_global() sets ("GLOBAL"), and every device path into V_GLO opens it as O_LIST (B_GLO → set_view + open_global, answer_no restores O_LIST, close leaves V_GLO).
  - look2 does page(V_GLO) without open_global: overlay O_NONE, list_n 0.
    - The title is then the stale list_title: blank in a fresh run, or "909 SEQ" left by an earlier list in the light run.
    - The body falls through to the 909 step grid.
  - A knob readout cannot draw over the real GLOBAL page, since it needs O_NONE. The real route shows "GLOBAL", touched or not.
  - No source change.
- A4 (left for the next look, not changed): where a page panel crosses the clear line, the panel face stops at that line with no bottom edge. No glyph is cut.
  - This happens on the HOME pattern grid under the 808 row, the BREAK GEN slice panel below the numbers, and the drum MIX fader panel at the box top.
  - It reads as the readout covering the panel. Flag it if the look wants a drawn edge there instead.
