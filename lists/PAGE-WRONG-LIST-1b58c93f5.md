> **NOT THE PASS. NOT THE CURRENT TASK. NOT A SECOND RULEBOOK.** 2026-12-02 02:20 VLAT.
> Follow `/workspace/dnbox-handoff/docs/superpowers/PAGE-WRONG.md`. Owner order: check all pages in one go; every page against the others and every element inside; note everything that doesn’t comply; only then fix everything in one go. A SHA is the pass only after you have checked the full-set recapture of that SHA yourself and the list is empty.
> Do not commit a fix of only the items below. Do not treat “looked, does not go on the list” as the look of a later SHA.

> This list is of `1b58c93f5` only. `5a1b3dd1` is not the pass. Look at all used firmware pages and the SMC popup of `5a1b3dd1` before changing source.

# One list — HEAD 1b58c93f5 — looked 2026-12-02 01:20–01:45 VLAT at 240×240

Do not commit this file. PAGE-WRONG.md was not rewritten. Source was not changed during the look.

## What was stood together

Used firmware pages and the SMC popup, dark and light, at 1×, same kind next to the same kind, and the same control / word / value / unit / picture wherever it appears. Seven questions of the whole page and of the elements (labels, values, units, glyphs, knobs, faders, peeks, popups, empty, off/unbound, locked/pickup).

- `/workspace/fw-ux-runs/full-look/` 183 sheets (HOME and modals, 909, 808, 303a Miami, 303b Chicago, BREAK, FX, GEN, MIX, PERF, SEQ, SONG, Chicago / Miami / S1-compact / SuperJ6 ENG, engine-seq, GLOBAL list, every list, every help, edge walks, settled, SMC dark+light).
- `/workspace/fw-ux-runs/full-look-extra/` light 808/909/brk/fx/gen/global/help/home/mix/list/seq/song/perf, WAITING FOR LOOPY PRO, readouts.
- `/workspace/fw-ux-runs/look2/host/` HEAD Chicago A, SuperJ6 A, compact S1 (not used), knob overlays including SEQ LENGTH.
- `/workspace/fw-ux-runs/look2/s1c/` 66 HEAD pages of the used Synth One direct editor (`X0X_S1C=1 X0X_SYNTHONE_PATCH=1`), including arp-0/arp-1 dark and light.
- Used clip painter (`smk_clip_lcd_draw` `#else`, not SMALL_CANVAS) and CK pages + strip.
- SMC eight-strip and footer, including the six frames the previous pass named, locked, pickup, mute/solo/rec, `--`. 4× of the name row and of WAVE `SAW/PUL`.

Not in scope: boot, crash, safe mode, calibration. Compact ENG S1 (no S1C) is not the used V_PART. Do not treat the walker S1 tiles as the used S1 pages; the used ones are the direct-editor set.

## Does not comply

1. **909 SNARE AMP, the `level_time==0` row** (dark p0/p1/p2, light, settled). Under the curve a leftover `D 32%` (`physical_stage_label` / `text_c(75,y+8)`: stage letter plus raw pot percent) sits on the same control as `DECAY 340MS`. 909 KICK of that same AMP shows only `DECAY 1.0S` (one-line + LEVEL/TIME footer, no D). Other 909 AMP ENV rows have no lone D. The snare list of this control is `340 ms` only. Q1 next to the kick. Q2 two marks for one control. Q3 `D 32%` is not the time, and is not the word the list or the kick uses. Q4 leftover. Fix: stop drawing that leftover label on the `level_time==0` path. Keep the graph. Keep `DECAY` and `dv_readout`. Do not restyle the graph. Do not add another name. Do not touch the kick LEVEL/TIME path or the AMP one-line.

2. **Synth One direct-editor ARPEGGIATOR RANGE, MODE, SPEED** (used V_PART, dark and light, arp-0 and arp-1). ON already has `GL_POWER`. Do not restyle ON. Do not restyle it to Chicago’s one-line. RANGE, MODE and SPEED are the generic 37px rail. ARP STEPS on the same page has bar pictures. The rest of the S1 editor has pictures that show the control. Chicago of the same four cells has power, octave stairs, mode arrow, clock. Q1, Q4, Q7. Fix: in `draw_s1_control`, put the existing Chicago octave stairs, `GL_UP` / `GL_DOWN` / `GL_BOTH`, and `GL_CLOCK` in the picture slot instead of the rail. Keep `s1_panel_value`. Do not add a bar. Do not redesign the row. MODE `SEQ` has no Chicago arrow; do not draw BOTH (that would lie). Do not change the unused compact ENG S1 arp.

3. **SuperJ6 ENG ARPEGGIATOR, all four cells ON, RANGE, MODE, SPEED** (A and the same row on B, dark and light, p4/p5). Text `OFF` `1 OCT` `UP` `1/16` and the bar, no picture. LFO/CHORUS on the same page has pictures. Chicago of the same four cells has pictures. Q1, Q4, Q5, Q7. Fix: in `draw_param_widget`, when `R_ARP` and the bank is JUNO, put those same pictures inside the widget layout that already reads (picture beside the value, keep the bar, keep the existing words). RANGE uses the same octave-stairs as `orig_strip_glyph` `chi && c==15`, not a new picture. Do not rewrite the words (`DOWN` must not become `DN`, `UP+DN` must not become `UP/DN`). Do not enable the dead `if(0)` CHI_ARP block. Do not dim. Do not touch Chicago. Do not touch S1 DSP.

4. **SEQ LENGTH knob overlay unit `16 stEps`.** The cell on that same page is `16 STEPS`. The list of that control is `16 STEPS`. FONT_S’s `e` bitmap is E, so `steps` paints `stEps`. The list and `cell_value` already use FONT_T when `unit[2]=='e'`, so the word reads STEPS. `draw_readout` still paints the unit in FONT_S. Q2, Q3. Fix: the same rule in `draw_readout`. Do not restyle FONT_S or any other unit. `beats` is not `unit[2]=='e'` and was not seen on a used overlay; do not extend the rule past the one the list already uses.

## Looked, does not go on the list

SMC G=3: `SAW/PUL` is complete and matches the footer; `TONE` / `LOW CUT`, `ATTACK` / `DEPTH`, `ATTACK` / `DECAY` / `ACCENT`, `DECAY` / `ACCENT`, `LOOP A` / `LOOP B` / `B CHANCE` / `PITCH` read as separate words at 1× dark and light. Locked, pickup, mute, solo, rec, `--` unbound, popup units. Keep G=3. Do not pair-tuck.

HOME and PERFORM, GEN, SONG, SEQ (empty piano is an empty pattern; TRANSPOSE is the full word; cell STEPS), BREAK, FX (`1/8.` tape, overlays `62 %` / `45 %`), Mix including WAVE / WET GR / MASTER / PARTS, PERF diagnostic, WAITING FOR LOOPY PRO, GLOBAL list, help, every list (including snare `340 ms` and SEQ `STEPS`), 808, 909 other voices, RIMSHOT, TUNE, KICK beater, TYPE pips, AMP ENV of toms/hats/clap/crash/ride, 808 untimed AMP ENV, 909 snare NOISE ENV, FONT_T caps, page-0 `13ms`, Chicago arp, Miami, S1 other direct-editor pages (osc, sub, voicing, filter, env, lfo, lfo routing pips, output, room, delay, phaser, comp, MAKEUP / FILTER MIX rails, ARP STEPS bars, ON power, chooser, SOUND), clip grid, CK pages and strip. Do not restyle these. Do not invent a drum / 303 / MIX-LEVEL overlay. Do not mark the unused compact S1 ENG arp.
