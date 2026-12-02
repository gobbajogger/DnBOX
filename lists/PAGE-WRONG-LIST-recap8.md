# PAGE-WRONG list — recap8 (current uncommitted tree)

Tree: /workspace/fw-ux HEAD 6f0cd654 (uncommitted), firmware/src/app/ui.c sha256
eec83f8c2b19c933b29861f79efa7c250fc723cc9f112e758840e13a330ee64d (checked before and after the look).
Done under docs/superpowers/PAGE-WRONG.md: one sitting, all seven questions, crops at 2x or more before any digit was marked.
This file is not committed.

## LIST

EMPTY.

No page in this tree fails PAGE-WRONG.md. The owner-protected and dropped items, and host-fixture values, are not marked, as in the briefs.
All marks from recap2 to recap7 and the recap7 notes still hold for this tree. Host pixels are the same as recap7 (0 diffs), so none of them moved.

## What was in the one sitting

Capture: /dev/shm/fwux-recap8 (one full capture, not overwritten). Sheets: /dev/shm/rv-recap8/sh (131).
All pages are 240x240. Dark and light were looked at where a page has both.

- **Host, by eye**
  - Counts: walk-dark 1537, walk-light 1537, rest_light 90, look2 63, smc 66, hdr 3, brk 16, brk-light 16, seqhelp 70, readout 242, mixsel 24, clip 5, clip-grid 5.
  - Sheets looked at: w-view 00-06, w-eng 00-03, w-misc 00-02, w-help 00-25, w-edge 00-13, w-list 00-25, rl 00-02, l2 00-01, smc 00-01, hdr, brk, brkl, sqh 00-01, clip, cg, ro 00-06, mixsel.
- **ck, 18 pages of THIS tree, by eye**
  - Light only, 240x138.
  - Looked at in ck-1x-r8.png at 1x and in ck-2x-r8-0..4.png at 2x.
  - No marks.
  - The pixels match recap6 ck for all 18, but recap6 was not used in place of this look.
  - The ck test passes: "PASS actual clip-key graphics: 17 selected-field states plus real bottom strip".
- **Tape (canvas replay), 3674 frames**
  - All tape sheets were looked at by eye: t-wv 00-06, t-ro 00-06, t-rl 00-02, t-l2 00-01, t-smc 00-01, t-sqh 00-01, t-brk, t-brkl, t-cg, t-clip, t-hdr, t-mixsel.
  - Tape is the same as the recap7 tape: 0 of 3674 frames differ.
  - Tape is the same as host except 2 frames, both hdr-clip. They come from the host stub smk_clip_lcd_draw, which never commits on SMALL_CANVAS. That leaves a stale A2/A1 roll, "A MIN SEED 03B0" and a row at y226. I saw this by eye in t-hdr-00. It is host-fixture, called that before, and not marked.
- **r8-touched feet on tape**
  - File: /dev/shm/rv-recap8/tape-feet8x-r8.png, at 8x, dark and light.
  - Frames: ro-mix-p1-sel0-k0, ro-mix-p1-sellast-k0, ro-mix-p2-sellast-k0, ro-brkgen-p0-k0, ro-brkgen-p1-k0.
  - Boxes: L (0,84,32,108) and R (208,84,240,108).
  - The bottoms of the fader strips and lanes sit clear above the top edge and rounded corners of the readout box. There is no clip, overlap or stray pixel. Same as host.

## Q6 (did only the broken thing change)

Yes.
- In ui.c, r8 moves one block from @@-6202 to @@-6207, past the extract end marker. Its body is unchanged.
- tests/host/prepare_clip_keys_render.py gains a test-only prelude: `#ifndef UI_DRAW … static int part_at(int); static const char *part_display(int);`.
- Host, tape and ck pixels are unchanged.

## Blocks

None.
- No tape ck is built. All ck has always been drawn with the host renderer, the ck painters are unchanged, and the r8 move is outside the ck code.
- So this is a coverage limit, not a blocker.

The pages are not called done here.
