# PAGE-WRONG LIST — recap6

Capture: /workspace/fw-ux-runs/fix-onego/recap6 (unpacked /dev/shm/fwux-recap6)
plus /workspace/fw-ux-runs/fix-onego/recap6-mixsel (unpacked /dev/shm/fwux-recap6-mixsel):
24 frames, 909 MIX p1 and 808 MIX p2, sel0 / selmid / sellast, none / k0, dark and light.
Same tree (no source change). Checked 2026-12-02 (Asia/Vladivostok).

## LIST

(empty)

No page in the recap6 capture, including the 24 mixsel frames, shows a wrong
element after the full look (walk dark/light 1537+1537, rest_light 90, look2 63,
smc 66, hdr 3, brk 16, brk-light 16, seqhelp 70, ck 18, clip 5, clip-grid 5,
readout 242 = 121 states, and all 24 mixsel frames at 2–8x).

Recap5 item 1 (MIX readout highlight square notch over the rounded foot) is
fixed on both corners: sel0-k0, selmid-k0, and sellast-k0, p1 and p2, dark and
light. The selected last-strip highlight follows the r8 curve with the same
anti-aliased edge as the left selected highlight. Faders, thumbs, values, and
L50/R50 unchanged.

## Implementer amendment (r7 size round, 2026-12-02 08:20 UTC+10)
- No looked pixel changed: readout 242 and mixsel 24 repainted into /dev/shm/fwux-readout7 and /dev/shm/fwux-mixsel7 are identical to recap6/readout and recap6-mixsel; rest_light, look2, smc, hdr, brk, brk-light, seqhelp repainted into /dev/shm/fwux-r7cmp are identical to recap6.
- Device-path finding: panel_foot (BREAK GEN foot, drum MIX ears and highlight clip) called px_blend straight from draw_readout. On the production small-canvas tape path (nightly flags X0X_CANVAS_TAPE/_FINAL) that is not recorded, so the device would not have drawn those feet, and a host tape build traps there (HEAD does not). It is now recorded through ui_pictogram (glyph UI_G_COUNT) and painted on replay. The probe impl-check/src/tape-probe.{c,sh} shows tape == plain host canvas for BREAK GEN p0/p1, drum MIX p1/p2 and 8 more pages, touched and untouched.
