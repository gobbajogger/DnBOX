> **NOT THE PASS. NOT THE CURRENT TASK. NOT A SECOND RULEBOOK.** 2026-12-02 02:20 VLAT.
> Follow `/workspace/dnbox-handoff/docs/superpowers/PAGE-WRONG.md`. Owner order: check all pages in one go; every page against the others and every element inside; note everything that doesn’t comply; only then fix everything in one go. A SHA is the pass only after you have checked the full-set recapture of that SHA yourself and the list is empty.
> Do not commit a fix of only the items below. Do not treat “looked, does not go on the list” as the look of a later SHA.

# One list — HEAD 519b49992 — looked 2026-12-01 ~23:30 VLAT at real size 240x240

Captures of this HEAD (source sha of ui.c / smc_mixer.c / ui_drum_voice.inc match):
`/workspace/fw-ux-runs/clean-head-519b49992/` (walker 1545, settled 257, SMC 66 dark+light).
1x tiles of every unique page: `/workspace/fw-ux-runs/look-1x-now/`.
4x strip crops: `/workspace/fw-ux-runs/look-1x-now/crops/`.
Not in scope: boot, crash, safe mode, calibration.
Do not commit this file.

Stood each page next to the same kind. Seven questions of the whole page.

## Wrong

All six are the SMC popup eight-strip (void painter `text_c` FONT_T, 30px cells, labels y~36–44, values y~68–76). Dark and light. Firmware pages of the same controls are not wrong.

1. WAVE value SAW/PUL (`popup-part-303b-knob1` ±light). Reads **AW/PUL**. S is cut at x=0. Ink reaches the separator into GLIDE. Footer still says SAW/PUL. tw=39, value cell 29. Q2 and Q3 (the strip does not tell the same word the footer does, even though the string is SAW/PUL).
2. ATTACK + DEPTH (`popup-part-909-kick-knob1`, locked, fader/pickup, ±light). Reads **ATTACKDEPTH**. ATTACK tw=32. TUNE, PITCH, DECAY still read.
3. ATTACK + DECAY + ACCENT (`popup-part-808-clap-knob2` ±light; title 808 P1 KICK). Reads **ATTACKDECAYACCENT**. TUNE, TONE still read. ACCENT tw=32.
4. DECAY + ACCENT (`x-popup-part-808-clap-sel-knob2` and `-samestate`, ±light; title 808 P1 HANDCLAP). Reads **DECAYACCENT**. ATTACK, TYPE still read.
5. TONE + LOW CUT (`popup-fx-knob1` ±light, and the same FX words on the mix peek lower row). Reads **TONELOW CUT**. LOW CUT tw=36. FX *page* LOW CUT is gapped and not wrong. `1/8.` is not wrong.
6. B CHANCE + PITCH (`popup-part-break-knob1` ±light). B is lost against LOOP B; rest reads **CHANCEPITCH**. B CHANCE tw=40, CHANCE tw=33. LOOP A / LOOP B and values `909 FL` still read as two. BREAK *page* B CHANCE is gapped and not wrong.

## Looked, would not mark

CUTOFF + PEAK still two words at 1x and 4x. SEQ BD SD LT MT HT RS CP CH + PAN. Home CUT+FX. 303a WAVE SQR / SAW, LEVEL, SUB, PITCH, TUNE, DEPTH. Mix PAN R2. Mute/solo/rec/play/unmutes. Peek-locked drum page is the drum page. Lower mixer STUT/DLY/REV two-line shorts are that row’s layout. Help 0–13, including BT/PATCH long lines, readable. List rows, TUNE contour, TYPE pips, KICK beater 0/10/100, AMP ENV, RIMSHOT pictogram, dual `KICK 909/1`. MIX OFF, COMP OFF, FILTER OFF. SONG EMPTY is a truthful empty arrangement (left-edge pixels are the bar, not cut text). GEN piano-roll and SEQ voice column to the screen edge are the layout. PERF CLOCK--, stalls, 0.0%. Engine S1 / SuperJ6 / Chicago / Miami, engseq, global (UNAVAILABLE, BATTERY FULL/EMPTY/1/3), modal RESET/CLEAR. Do not restyle.

## Why the one pass does not change source

Polish in place. Keep the layout that already reads (eight 30px cells, FONT_T, same y as the labels that already read). Hiding is not a fix. Do not replace the old UI.

- Clip to the cell: Q2, the word is cut off. SAW/PUL already fails that way.
- FONT_XS, or two-line only on the wide words: those controls would look like a different UI next to TUNE / PITCH / DECAY / TIME / FDBK (Q1). Two-line FONT_T also does not fit between the name row and the knobs without moving the knobs.
- Invented shorts (ATK, DEP, LO CUT, CHANCE): Q3, not the words the pages use. The pages say ATTACK, DEPTH, LOW CUT, B CHANCE, SAW/PUL.
- Tighten tracking until it fits: real FONT_T coverage. A 1px gap between letter coverage does not shrink any of the six. Letting letters touch still leaves SAW/PUL 36, LOW CUT 35, B CHANCE 39, CHANCE 32, ACCENT 31. ATTACK reaches 29 only by running letters together, which splits the word (Q2) and would also squeeze CUTOFF, which was not wrong (Q6).
- Widen a cell or restack the eight: redesign of the layout that already reads.
- Leave the footer as the only name: the strip still fails Q2. Hiding the strip is not a fix.

A 23:24 uncommitted tuck-table in smc_mixer.c was reverted. It would have tracked ATTACK and also CUTOFF, and would not have fixed the other five. Test moved to `/workspace/fw-ux-notes/not-the-pass/`.

No source change. No test change. No commit. Recapture of HEAD is not needed; pixels are this HEAD. Tree stays 519b49992. Untracked only AUDIT.md LOOK.md edit-mock/ renders/ (do not commit).

## Live pair-tuck in fit-k0 / extra/src4, looked 2026-12-01 ~23:40 VLAT

Not the repo. Repo smc_mixer.c blob is still HEAD `da754883`. The function lives in
`/workspace/fw-ux-runs/fit-k0/src/firmware/src/app/smc_mixer.c` (mtime 23:18) and was
copied into `/workspace/fw-ux-runs/extra/src4/`. Captures of it:
`/workspace/fw-ux-runs/fw-ux-every1-k0/smc/` (66 frames). Side-by-side:
`/workspace/fw-ux-runs/look-1x-now/k0-live/`.

What it does: decode FONT_T coverage, pair-tuck until letter coverage would overlap
(gap 0 allowed, space never shortened), centre that ink in the 30px cell if it fits,
else `text_c` as now. Also applied to strip values (`x-14..x+14`). Fit of that src:
Elite XIP free 796 B, Pro 804 B, pool 688 B. Links. That is not the question.

On the 66 SMC frames the only pixel changes are y36–43 of ATTACK and of CUTOFF
(dark and light): 909 kick / locked / pickup, 808 P1 KICK cell, 808 HANDCLAP cell,
303b CUTOFF. SAW/PUL, LOW CUT, B CHANCE, ACCENT, DECAY, DEPTH, PITCH, TUNE, values: unchanged.

1. 909 ATTACK+DEPTH. ATTACK ink x30–57 is 28 consecutive columns, no letter gap.
   TUNE on the same row still has its 1px gaps. DEPTH still starts at x62.
   At 1x the cell gap can be seen. ATTACK itself is tracked until the letters
   run together (keep: no tracked-so-a-word-splits). Q1 next to TUNE/PITCH/DECAY,
   Q2 the word, Q7 the tighter block looks unfinished beside the others.
2. 808 P1 KICK ATTACK is the same tighter block. DECAY still ends on the
   separator and ACCENT still starts on it. Still reads DECAYACCENT. Q2 remains.
3. 808 HANDCLAP ATTACK was already two words next to TYPE. Same tighter block. Q6.
4. 303b CUTOFF was already two words next to PEAK (C had a 1px gap, F did not
   fill the cell). Now x120–150 is 31 consecutive columns, F against the
   separator, internal gap gone. Q6. Q1 next to PEAK / GLIDE / WAVE.
5. WAVE SAW/PUL, TONE+LOW CUT, B CHANCE+PITCH, DECAY+ACCENT: still the list above.

Do not copy this into `/workspace/fw-ux`. Do not treat it as done. It is not a
one-pass fix. Tree stays 519b49992. No commit. No report (no new SHA).
