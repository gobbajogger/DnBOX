> **NOT THE PASS. NOT THE CURRENT TASK. NOT A SECOND RULEBOOK.** 2026-12-02 02:20 VLAT.
> Follow `/workspace/dnbox-handoff/docs/superpowers/PAGE-WRONG.md`. Owner order: check all pages in one go; every page against the others and every element inside; note everything that doesn’t comply; only then fix everything in one go. A SHA is the pass only after you have checked the full-set recapture of that SHA yourself and the list is empty.
> Do not commit a fix of only the items below. Do not treat “looked, does not go on the list” as the look of a later SHA.

> This check is of the six SMC words on `1b58c93f5`. A pixel-diff against HEAD is not the look.

# Check of the one pass — 1b58c93f5 on lane/fw-ux-20261201 / draft PR #1031

List: /workspace/fw-ux-notes/PAGE-WRONG-LIST-519b49992.md (the six SMC eight-strip words).
Do not commit this file.

Place: SMC_ROW_GAP 3. Natural FONT_T, centred on the 30px strip. Left clamp only (SAW/PUL).
L→R push of the right-hand word. No right-clamp, no tracking change, no XS, no short, no hide.
Name row, faders, y=30 `--` unchanged. Value-row separator gapped only when a value covers that x.
Both painters. Not pair-tuck.

Recapture from the repo tree (mixer blob 6cb198848, same pixels as the looked g3-build):
- SMC 66: /workspace/fw-ux-runs/g3-pass/smc/  PASS fwux_smc1. 18 frames differ from HEAD, all the six ±light, locked-909 ±light, 909 pickup ±light, clap-sel + samestate ±light. Pixel-identical to /workspace/fw-ux-runs/nudge-pass/smc-g3-build/.
- Settled 260: /workspace/fw-ux-runs/g3-pass/settled/  0 pixel diffs vs HEAD.
- Walker 1545: /workspace/fw-ux-runs/g3-pass/walker/  PASS, 0 pixel diffs vs HEAD.
- Look 1x/4x dark and light: /workspace/fw-ux-runs/g3-pass/look/

Looked at 1x and 4x next to HEAD. The six read as separate words. SAW/PUL full at x=0, 14 still under GLIDE, no line through the value. TUNE/PITCH/DECAY/LOOP A/LOOP B/CUTOFF/WAVE and the rest of each page stayed put. Mix, home, seq, 303a, peeks, fader values unchanged. Would not mark the six now. Did not restyle what was not wrong.

Host test: PASS smc strip words (356 checks). tests/host/smc_strip_words_test.c, run smc-strip-words in tests/run_tests.sh.

Fit of this mixer, nightly-direct, XIP_MIN=0 (default), no PSRAM, ld / APP_CODE_MAX / XIP LENGTH unchanged:
/workspace/fw-ux-runs/fit-g3-words/summary.txt
Elite rc=0, image 551428 B, XIP free 1244 B, pool margin 688 B
Pro   rc=0, image 551420 B, XIP free 1252 B, pool margin 688 B
HEAD was Elite 1756 / Pro 1764 / pool 688. APP_CODE_MAX still 552672 B.

Committed only firmware/src/app/smc_mixer.c, tests/host/smc_strip_words_test.c, tests/run_tests.sh.
Regular push. Not merged. Not published. SHA 1b58c93f5eaba44a73102f4a61a1415c6ae624f0.
