# PAGE-WRONG LIST — recap7 (current uncommitted tree)

Tree: /workspace/fw-ux HEAD 6f0cd654, firmware/src/app/ui.c sha256
2623684213a4105d6eb209c7350dffad86c3fb648a60e1d462b4d329852521bb (confirmed before the look),
diff fix-onego-r7.diff. Capture: /workspace/fw-ux-runs/fix-onego/recap7 -> /dev/shm/fwux-recap7.
Looked 2026-12-02 (Asia/Vladivostok), one sitting, per docs/superpowers/PAGE-WRONG.md.

## LIST

Page marks: EMPTY.

No used page in this capture fails the seven questions, host or tape, dark or light.

## Look status: NOT COMPLETE (ck)

The 18 used clip-key (ck) pages were not captured of this tree, so they were not looked at.
Recap6's ck is not this tree and was not used. The look of this tree is complete only after
ck is captured of this tree and looked at with the rest.

Cause: the r7 ui.c places readout_covers()/panel_foot() between `static uint16_t dim(` and
`/* the radius that suits a box`, the range that tests/host/prepare_clip_keys_render.py
extracts. The extract then fails (BAND_H, SOUND_FACE, SOUND_EDGE undeclared; UI_DRAW
unknown). Confirmed without changing source:
`OUT=/dev/shm/rv-recap7/ckout sh tests/host/ui_clip_keys_render_test.sh` -> rc=1.
This is a tree/harness break, not a page element. It must be fixed in the same one go
(source placement or extract), then ck recaptured and looked at.

## What was in the one sitting

- Host, 240x240, sheets of every frame: walk-dark 1537 + walk-light 1537 (view, engine,
  global/modal/home, help, edge, list), rest_light 90, look2 63, smc 66, hdr 3, brk 16,
  brk-light 16, seqhelp 70, readout 242 (121 states dark+light), clip 5, clip-grid 5, mixsel 24.
  Host decodes pixel-identical to looked recap6 (3674/3674, checked independently).
- Tape (X0X_CANVAS_TAPE=1, _FINAL=1, UI_SMALL_CANVAS=1, TAPE_DMA_OVERLAY=1, TAPE_THIN_RASTER=1):
  readout 242, mixsel 24, brk 16, brk-light 16, rest_light 90, look2 63, smc 66, seqhelp 70,
  hdr 3, clip 5, clip-grid 5 by eye; tape walk-dark/light 1537+1537 by eye on the view walk
  (every view and part, dark/light, 7 sheets), the rest of the tape walk by decode only.
  3672/3674 tape frames decode identical to host. At 8x on tape: MIX rounded ears (p1/p2 sel0, sellast, k0)
  and BREAK GEN slice-panel foot (p0/p1 k0) draw as on host; readout clears, HOME/LIVE STEPS,
  PATTERNS foot, BREAK SEQ slices, help boxes as on host.
- hdr-clip-dark / hdr-clip-light (the 2 tape≠host): the body under the LP header comes from
  the host fixture stub smk_clip_lcd_draw in tests/host/smc_ui_test.c (cv_begin + one cv_rect,
  no SMALL_CANVAS commit). On tape it never commits, so the frame keeps the previous screen
  (A2/A1 roll, "A MIN SEED 03B0", dark body in light) plus one stub row at y226 x12–223.
  This is the listed host-fixture "clip-art hdr", not a device page. The device clip body
  (main_fm1.c smk_clip_lcd_draw via actual_clip_grid.inc) is the tape clip/clip-grid set,
  identical to host. hdr-wait-light matches. LP header and P1 SEQUENCE foot match host.
- Q6 on r7 source: host output is unchanged from looked recap6 in every frame; tape now
  draws the panel_foot (UI_G_COUNT via ui_pictogram) that host accepted. Nothing else moved.
- Prior marks of lists through recap6 still hold. Owner constraints and host-fixture values
  not marked.
