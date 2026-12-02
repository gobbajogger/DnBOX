# PAGE-WRONG list — recap4 (capture /dev/shm/fwux-recap4, 242 readout PNGs / 121 states + full walk set)
Not committed. Outside repo. Pixel coords are 240x240 frame coords.

1. HOME LIVE STEPS readout (ro-home-p0-live-k0..k3, live-tempo; dark + light): the recap3 item-1 cut is NOT fixed here.
   A 3-row sliver of the BREAK pill row stays above the readout box: pill top border y86, fill y87–88 (rounded top
   corners), then cut square at y88; clear starts y89. 808 pill ends at y83, gap y84–85, so the clear line falls
   inside the BREAK pill instead of in a gap / closing the panel.
   Dark: border (32,56,57) fill (16,24,24). Light: border (180,194,180) fill (255,255,246). Identical across k0..k3/tempo.
   (Q2 element incomplete, Q7 — PATTERNS view now closes its panel, LIVE STEPS does not.)

2. 909 MIX / 808 MIX readout (ro-mix-p1-k0, ro-mix-p2-k0; dark + light) — A6: the fader panel (x4..235) is cut square
   at y102. From y103 down it is cleared to bg beside the box (x4–7 = 000808 dark), so it is neither closed nor
   continuing behind the box. The panel's square bottom ends stick out 4 px past the box's rounded corners at
   x4–7 and x232–235, y102. HOME and BREAK GEN now close their panel with a foot; MIX p1/p2 do not (Q7, same cut class).
   Not asking for a restyle: thumbs/faders hidden behind the box are fine as covering. Only the open square edge.

3. HOME readout, FILTER value (ro-home-p0-k2, ro-home-p0-live-k2; dark + light): "OFF" is drawn in the small
   secondary style — glyph top y125 vs y120 for every other boxed value, ink (156,170,172) dark / (65,80,57) light vs
   (222,230,222) / (24,40,24) for all other values. Every other boxed readout value, incl. the same word OFF
   (PERF STALLS OFF, 303 PAT SOUND OFF, CHICAGO FREE PLAY OFF), uses the big bright value font, and the HOME page
   itself shows FILTER "OFF" in the big value style. Only this readout differs (Q7). Checked at 4x.

4. (minor) HOME PATTERNS readout foot, right corner (ro-home-p0-k0..k3/tempo, light most visible): the r8 foot arc
   meets the 16th 808 cell (x225–234, y76–87). At x234 y85–87 the cell touches bg and x235 is bg from y84, where
   the page keeps a 2 px fill margin round the cell; corner pixel 205 vs 213 on other cells. Visible at 2–8x in
   light, not in dark. Foot profile otherwise matches the page panel exactly.

## Implementer notes (recap4 pass, still uncommitted on 6f0cd654)
- 1 LIVE STEPS: the readout clear now starts at screen y108, under the BREAK pill, so the pill runs on whole behind the box (its own rounded end, not a 3-row sliver). The 808 pill is untouched.
  - The pill's range line "1-16 / 16" is not drawn while the box is up, because the box top would cut through it. It is the same rule as the covered 303 note name. The name "BREAK" and the step cells stay.
- 2 909 MIX / 808 MIX: the fader panel closes with the same r8 foot as HOME and BREAK GEN, ending at y102 where the box starts. The 4 px square ears are gone. The faders, thumbs and the selected strip are the page's.
  - The selected strip's highlight loses its lowest-left corner pixels inside the foot's corner, because the foot is drawn over them.
  - Mix L50/R50 and SMC_ROW_GAP are not touched.
- 3 HOME FILTER "OFF": the master formats a value with no leading digit as a bare unit, so the readout drew it as the small grey unit. A T_MST value with an empty number is now drawn as the number, in the big white face, as PERF STALLS OFF and the page do. Other boxed values are not touched.
- 4 HOME PATTERNS foot: the foot is moved down into the gap above the BREAK row, to y93 (it was y88), and the clear starts at y94. The 808 row's 16th cell keeps the page's 2 px face margin, checked pixel for pixel (x225..235, y76..89). Cells and rows are not moved.
  - Possible next look: the panel now shows 5 rows of face under the 808 cells before its foot, where the page shows the gap before the BREAK row.
