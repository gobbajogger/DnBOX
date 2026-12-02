# PAGE-WRONG list — recap5 (capture /workspace/fw-ux-runs/fix-onego/recap5 -> /dev/shm/fwux-recap5)

Full set opened: walk-dark 1537, walk-light 1537, rest_light 90, look2 63, smc 66, hdr 3, brk 16, brk-light 16,
seqhelp 70, ck 18, clip 5, clip-grid 5, readout 242 PNG (121 states x dark/light). 102 contact sheets + 2x-8x crops.

## 1. MIX p1 / p2 readout (ro-mix-p1-k0, ro-mix-p2-k0; dark and light) — selected-strip highlight cut square inside the new r8 foot corner
- Q2 / Q7. The panel now closes at y102 with an r8 foot; the ears are gone (OK). But the selected strip's
  highlight (dark 0x203839 / light sage) is not clipped to the arc: a rectangular block x5–11, y95–101 is
  replaced by panel face (dark 0x101818 / light cream). The arc only needs x4 @ y95–98, x5 @ y99, x6 @ y100,
  x7 @ y101, x9–10 @ y102, so the highlight loses a square notch instead of following the curve.
- Visible at 2x (clear in light: cream square bite out of the sage strip's lower-left, above the orange arc).
  Same in p1 and p2, dark and light. Crop: /dev/shm/rv-recap5/mixedge.png (cols 1 and 3 vs col 4 "none").
- Fix the clip only (follow the arc, like the face fill already does). Do not restyle or shorten faders;
  thumb at y97 from x12 and faders are untouched and must stay.

## Implementer notes (recap5 pass, still uncommitted on 6f0cd654)
- 1 MIX p1/p2 selected-strip highlight: fixed. For a fill-only panel (edge==face), panel_foot now clips the already-drawn face and highlight to the r8 arc: pixels outside become the background, pixels inside stay, the arc is anti-aliased against the background. It no longer wipes the corner and refills it with face, which had left the square notch.
  - The night_panel foot (BREAK GEN) is unchanged: it still uses the previous edge/face rebuild.
  - Faders, thumbs, Mix L50/R50 and SMC_ROW_GAP are not touched.
  - Checked p1 and p2, dark and light, left strip selected (default) and last voice selected (right corner), and the unselected corner.
- Nothing else noticed.
