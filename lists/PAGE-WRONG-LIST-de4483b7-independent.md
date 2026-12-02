# PAGE-WRONG list, de4483b7 (ui.c eec83f8c), independent look of recap8 — NOT EMPTY

Looked by: independent verifier, 2026-12-02 09:17-09:30 VLAT. Not committed. Source untouched.
Capture: /dev/shm/fwux-recap8 (= /workspace/fw-ux-runs/fix-onego/recap8.tar). Taken 08:58-09:05 VLAT
from /workspace/fw-ux with ui.c eec83f8c (mtime/ctime 08:41:41, unchanged since; committed blob f79415d7 = same bytes).
recap8 is byte-identical to recap7 (7348/7348 PNGs). Product canvas-tape set is byte-identical to host except hdr-clip-dark/light.
Tape CK was NOT built (cc rc=1, ck_page_draw conflicting types) -> no CK on the product tape path.

## What I actually looked at (real size 1:1, dark|light side by side, 4 tiles per row)
- ALL walker base pages, dark+light: view-*, engine-* (Chicago/Miami/S1/SJ6 A+B), engine-seq-*, global-*, modal-*, home (244 x 2).
- ALL SMC popup/peek frames, dark+light (64 unique).
- ALL CK 18 (light only; the capture has no dark CK), clip 5, clip-grid 5, hdr 3 (+ tape hdr 2).
- SAMPLES only: help 8/518 per theme, list 8/505, edge 8/214, readout 16/242, mixsel 12/24, brk 8/16 pairs,
  seqhelp 16/70, look2 16/63, rest_light 16/90. These sets were NOT looked frame by frame.
Zooms (4x) used to confirm each mark below.

## Marks (things that do not comply)
1. Q3 — Same value, two spellings of its unit. Expanded rows: 13ms, +0.1st, 205Hz, 841ms, 1.8s. Collapsed rows and
   graph axes of the same pages: 13MS, +0.1ST, 205HZ, 841MS, 1.8S, DECAY 1.0S, DECAY 340MS, 2600MS, 0 MS, 4.04S.
   Every 909/808 voice page p01/p02 (e.g. walk-*/view-01-part-00-voice-00-page-00 vs -page-01), SMC peek "DECAY 1.0S".
   (The tiny face appears to set caps only; source appends "ms" lowercase in dv_curve_row.)
2. Q5/Q4 — 909 KICK, AMP row selected (view-01-part-00-voice-00-page-01, look2/909-bd-amp-p01, readout/ro-909part-p1):
   the expanded AMP panel is hollow — only "DECAY 1.0S" in its header, empty body. 909 SNARE with AMP selected draws
   its curve inside the panel (voice-01-page-01).
3. Q2 — GLOBAL list and every sub-list (MIDI + CLOCK, BLUETOOTH, AUDIO, KEYS + SCREEN, PROJECT, SYSTEM, PERF list),
   dark and light: the row name's cap tops sit on the pill's top stroke (selected "MIDI + CLOCK"/"CLOCK OUT" ride the
   green/grey outline); name is high, value low-right, neither on the row's middle.
4. Q5 — KEYS + SCREEN, SYSTEM (3 rows) and PERF list (2 rows): rows stretched to ~44 px, name pinned top-left,
   value bottom-right; hollow pills (global-section-3-*, global-section-5-*, rest_light/light-list-view-07-*).
5. Q1/Q3 — MIX page 4 (MASTER) vs page 5 (WAVE), all parts, dark+light (view-04-part-*-page-03 vs -page-04):
   WET GR is a one-line pill "WET GR 0 dB" on one and a two-line box "WET GR / 0 dB" on the other; the curve area is
   unframed on MASTER and framed on WAVE; "AUDIO LOAD  0%" vs "AUDIO LOAD 0%" spacing.
6. Q3 — BREAK SEQ panel counters "1 / 3", "2 / 3", "3 / 3" (spaced); every drum/voice page uses "1/3", "2/2".
7. Q2 — PERF: "GUARD 0x" reads as a cut-off hex prefix; it is a count (source: put_i(count) then "x").
8. Q2 — SONG (view-06-*, smc/popup-song-knob1): the "1 EMPTY" row pill is ~10 px; "1" sits on the pill's left stroke
   and the text touches the top stroke.
9. Q3 — SMC "909 B1 PAN" strip heads are "BD SD LT MT HT RS CP CH" in the SEQ-view popup (popup-seq-909-fader2,
   x-popup-seq-909-mute7/solo3) but "1 2 3 ... 8" in the MIX-view popup of the same bank (popup-mix-909-fader1/knob2);
   pages say KICK/SNARE..., and ui.c's own note says "never BD/SD on screen".
10. Q2/Q3 — SMC "CHI P1 OSCILLATOR" (popup-part-303b-knob1 dark+light): WAVE value "SAW/PUL" overruns its column across
    the divider into GLIDE's "14"; the CHICAGO page shows the same WAVE as "SAW".
11. Q3 — Synth One is "S1 A"/"S1 B" when both voices are S1 (engine-2-*), "SYNTH ONE" otherwise (engine-seq-2-*);
    every other engine keeps its word and adds A/B (SUPERJ6 A, MIAMI B, CHICAGO A).
12. Q1/Q5 — CK pages (ck/png/page-1..3-field-*): plain two-column text list with no panel, pill or picture, unlike
    every other page; pages 1 and 2 leave the right half empty and a wide gap above the keys.
13. Q2 — CK keys strip (ck/png/keys-strip): SCALE / ARP chip words in pale blue/green on near-white are hard to read;
    a lone "-" under "C MAJOR" needs guessing.
14. Q1/Q3 — FX: the second-effect chip sits left ("FEEDBACK 35%", a DELAY value, under the REVERB column) on page 1
    and right of centre ("RV DECAY 62%", a REVERB value, under the DELAY column) on page 2.

## Could not resolve from the capture (not marked, not passed)
- tape/hdr/hdr-clip-light: product tape path draws a black piano-roll area (A2/A1, "A MIN SEED 03B0") under the LP
  header in the LIGHT theme; host draws a flat blue placeholder. Cannot tell which the device shows.
- look2/readout-glo-k1: GLO view with an empty title bar over a 909 SEQ grid. Harness-forced state; reachability unknown.

## Not looked / gaps
- help, list, edge, readout, seqhelp, look2, rest_light, brk, mixsel: sampled only (counts above).
- No dark CK in capture. No CK on the tape path (build failed). CK renderer used a copied test
  (/workspace/fw-ux-runs/pass3/look-onego/ck-light/ui_clip_keys_render_test.c sha256 a124f105...), not the committed
  tests/host/ui_clip_keys_render_test.c (81aee2df...).
- Capture is of the lane tree (base e7333f30), not of the lane merged onto integration f087d5ed.
