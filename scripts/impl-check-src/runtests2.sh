#!/bin/sh
T=/workspace/fw-ux-runs/fix-onego/impl-check/tests/$1; mkdir -p $T; : > $T/summary.txt
cd /workspace/fw-ux
one() { n=$1; shift; "$@" > $T/$n.log 2>&1; echo "$n rc=$? $(grep -E 'FAIL|PASS' $T/$n.log | tail -1)" >> $T/summary.txt; }
( export X0X_S1C=1 X0X_SYNTHONE_PATCH=1 X0X_HOST_DEFS="-DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1"
  one ui_synthone_tape env SMC_UI_OUT=$T/o-tape sh tests/host/ui_synthone_tape_test.sh
  one ui_playback_raster env SMC_UI_OUT=$T/o-raster sh tests/host/ui_playback_raster_test.sh
  one display_canvas_ab sh tests/host/display_canvas_ab_test.sh )
( unset X0X_S1C X0X_SYNTHONE_PATCH X0X_HOST_DEFS
  one default-page-wrong env SMC_UI_OUT=$T/o-dpw sh tests/host/ui_page_wrong_6f0cd654_test.sh
  one default-brk-slices env SMC_UI_OUT=$T/o-dsl sh tests/host/ui_break_seq_page0_help_slices_test.sh
  one default-chance env SMC_UI_OUT=$T/o-dch sh tests/host/ui_chance_framebuffer_test.sh
  one default-adsr env SMC_UI_OUT=$T/o-dadsr sh tests/host/chicago_adsr_graph_test.sh )
echo DONE >> $T/summary.txt
