# fw-ux evidence, 2026-12-02 (Vladivostok time)

Evidence for lane `lane/fw-ux-20261201` of gobbajogger/DnBOX, draft PR #1031.
This branch holds evidence only. It is not source and it is not part of the PR.
Everything here is **work in progress. Nothing here says the pages are done.**

## Which tree is which

| Name | Tree | ui.c |
|---|---|---|
| recap8, fit-r8, fix-onego-r8.diff | lane commit `de4483b7` (old lane base, before integration f087d5ed) | sha1 prefix `eec83f8c` |
| recap9, combine-int | lane UX combined onto integration `f087d5edc1d17a691cd62f1ea93151be464f3011`, committed as lane commit `fb8314969f345a75918df1b0ef15ebd288b901ca` (a merge of f087d5ed) | sha256 `398ef2dec725926ca471a4271706c9796f8136f945e45861fc7ffb420f404e5f` |

## Status, stated plainly

- **recap8 "PAGE-WRONG-LIST EMPTY" is disputed.** `lists/PAGE-WRONG-LIST-recap8.md` says empty. An independent worker looked at recap8 and wrote `lists/PAGE-WRONG-LIST-de4483b7-independent.md` with 14 marks. That independent look also did not cover every frame in one sitting (it sampled help, list, edge, readout, seqhelp, look2, rest_light, brk, mixsel), so its 14 marks are not the complete list either.
- **recap9 has NOT been fully looked.** There is no `PAGE-WRONG-LIST-recap9` file. The recap9 frames are captured only. recap9 is the combined tree, so it is a different tree from the one recap8 was looked at on.
- **Host tests on the combined tree are not green.** `host-tests/combine-int/tests-a/summary.txt`: `ui_readout_clear_test` fails at tests/host/ui_readout_clear_test.c:115 (`fb[y*240+x] == bg`) on 303 SEQ, where the integration piano roll key strip is. Other rc!=0 entries in that summary: composed-ui-identity, chicago-readout, selected-adsr-readout, ui-synthone-patch-compact, display_canvas_ab, ui_gen_keyed_roll. composed-ui-identity, chicago-readout, selected-adsr-readout, ui-synthone-patch-compact and display_canvas_ab also fail on plain integration (`tests-int/summary.txt`), so they are not new from the lane. No one has yet separated what is old from what is new for the rest.
- **Fit of the combined tree has not been measured.** fit-r6/r7/r8 are of the lane base only. fit-r6 overflowed XIP by 252 B (Elite) and 244 B (Pro). fit-r7 and fit-r8 fit with XIP free 64 B (Elite) and 72 B (Pro), pool margin 688 B. Integration has only 12 B Elite / 20 B Pro free and the lane UX costs about 576 B, so the combined image very likely does not fit as it is.
- No tape CK and no dark CK were done on a committed tree for recap8. For recap9, `ck`, `ck-committed` and `ck-dark` raw dumps were taken (see below), but nobody has compared them.

## Folders

| Folder | What | Of which tree | Status |
|---|---|---|---|
| `lists/` | All PAGE-WRONG-LIST-* and the CHECK note: 1b58c93f5, 519b49992, 5a1b3dd1, 6f0cd654, recap2..recap8, de4483b7-independent | each name says its own tree | no recap9 list exists. recap8 EMPTY is disputed (see above) |
| `diffs/` | `fix-onego*.diff` (one-go fix diffs, r1 to recap5, r7, r8) and `combined-vs-integration.diff` (combined tree minus integration f087d5ed) | fix-onego: lane base. combined: ui.c 398ef2de | |
| `fit/fit-r6, fit-r7, fit-r8/` | summary.txt, elite.log, pro.log, run log. Text only, no build trees or binaries | lane base | see Status |
| `host-tests/impl-check/` | .log and .txt from host test runs of the lane fixes (no binaries, no output PNGs) | lane base | |
| `host-tests/combine-int/` | tests-int (plain integration), tests-a and tests-cmb2 (combined tree), plus runtests.sh and basetests.sh | integration / combined | combined has failures, see Status |
| `captures/recap9/` | Host captures of the combined tree, dark and light, every sub-set (walk-dark, walk-light, rest_light, look2, smc, hdr, hdrpads, brk, brk-light, brkdirect, clip, clip-grid, mixsel, readout, seqhelp, s1route), the `tape/` captures, `compare-vs-recap8.txt`, recap.log, build logs and generated .inc/.c/.h inputs | combined, ui.c 398ef2de | captured, NOT fully looked |
| `captures/recap8/` | Same sets for the lane base, `tape/` captures, cmp-vs-recap7 and cmp-tape-vs-host text files | lane base, ui.c eec83f8c | looked as "EMPTY", disputed |
| `captures/ck-r8/` | CK PNGs (keys strip and page fields) | recap8 CK | |
| `captures/recap9/ck-from-raw`, `ck-committed-from-raw`, `ck-dark-from-raw`, `captures/recap8/ck-from-raw` | PNGs that I converted from the `.rgb565be` CK raw dumps with `scripts/impl-check-src/ck2png.py` logic (240x138, big-endian RGB565, channels floored). The raws themselves are not pushed. | recap9 / recap8 | derived by conversion, not a direct capture |
| `scripts/` | capture scripts `recap*-capture.sh`, `recap7-tape.sh`, `recap.sh`, `recap2.sh`, and `impl-check-src/` (paint programs, tape probes, helpers) | | |

## Left out, and why

- `.rgb565be` / `.rgb565` raw framebuffers (small, redundant with the PNGs, and the CK ones are converted above).
- Test and render binaries, `*.tar` capture bundles (1.4 GB each), build trees, fit `src/` trees, `.su` files.
- Test output PNGs under impl-check/tests (only their text logs are pushed).
- Captures of recap2..recap7 (their tars and dirs exist on the box only).
- Source files of the lane (they are in the PR branch). No AUDIT.md, LOOK.md, edit-mock, renders, DEFECTS.md.
- No tokens, .env or credentials. A pattern scan of every text file found none.
