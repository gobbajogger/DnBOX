#!/bin/sh
# combined-tree host tests; outputs in /tmp/cmb-o (removed after each test), logs kept
T=/workspace/fw-ux-runs/combine-int/tests-$1; mkdir -p $T; : > $T/summary.txt
cd /workspace/fw-ux
O=/tmp/cmb-o
one() { n=$1; shift; rm -rf $O; mkdir -p $O; "$@" > $T/$n.log 2>&1; rc=$?; echo "$n rc=$rc $(grep -E 'FAIL|PASS|ok' $T/$n.log | tail -1 | cut -c1-120)" >> $T/summary.txt; rm -rf $O; }
( export X0X_S1C=1 X0X_SYNTHONE_PATCH=1 X0X_HOST_DEFS="-DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1"
  one readout-clear env SMC_UI_OUT=$O sh tests/host/ui_readout_clear_test.sh
  one page-wrong env SMC_UI_OUT=$O sh tests/host/ui_page_wrong_6f0cd654_test.sh
  one brk-slices env SMC_UI_OUT=$O sh tests/host/ui_break_seq_page0_help_slices_test.sh
  one chance env SMC_UI_OUT=$O sh tests/host/ui_chance_framebuffer_test.sh
  one chicago-adsr-graph env SMC_UI_OUT=$O sh tests/host/chicago_adsr_graph_test.sh
  one smc-strip-words env SMC_UI_TEST_FILE=tests/host/smc_strip_words_test.c SMC_UI_OUT=$O sh tests/host/smc_ui_test.sh
  one composed-ui-identity env SMC_UI_TEST_FILE=tests/host/composed_ui_identity_test.c SMC_UI_OUT=$O sh tests/host/smc_ui_test.sh
  one break-seq-phase env SMC_UI_TEST_FILE=tests/ui_inventory/break_seq_phase.c SMC_UI_OUT=$O sh tests/host/smc_ui_test.sh
  one break-seq-metadata env SMC_UI_TEST_FILE=tests/ui_inventory/break_seq_metadata.c SMC_UI_OUT=$O sh tests/host/smc_ui_test.sh
  one chicago-readout env SMC_UI_OUT=$O sh tests/host/chicago_readout_test.sh
  one selected-adsr-readout env SMC_UI_TEST_FILE=tests/host/ui_selected_adsr_readout_test.c SMC_UI_OUT=$O sh tests/host/smc_ui_test.sh
  for t in ui_gen_keyed_roll ui_owner_units ui_drum_glyph ui_808_stage_rows ui_drum_amp_graph ui_break_direct_select ui_synthone_direct ui_synthone_tape ui_playback_raster; do
    one $t env SMC_UI_OUT=$O sh tests/host/${t}_test.sh $O; done
  one ui-pattern-field-dispatch sh tests/host/ui_pattern_field_dispatch_test.sh $O
  one chicago-modulation-controls sh tests/host/chicago_modulation_controls_test.sh $O
  one chicago-drive-controls sh tests/host/chicago_drive_controls_test.sh $O
  one ui-synthone-patch-compact env SMC_UI_TEST_FILE=tests/host/ui_synthone_patch_test.c SMC_UI_OUT=$O sh tests/host/smc_ui_test.sh
  one ui-synthone-frames env SMC_UI_TEST_FILE=tests/host/ui_synthone_frame_test.c SMC_UI_OUT=$O sh tests/host/smc_ui_test.sh
  one ui-drum-tune-role python3 tests/host/ui_drum_tune_role_test.py
  one ui-owner-copy python3 tests/host/ui_owner_copy_test.py
  one break-preview-integration env SMC_UI_TEST_FILE=tests/host/break_preview_midi_test.c SMC_UI_OUT=$O sh tests/host/smc_ui_test.sh
  one original-release-ui sh tests/host/original_release_ui_test.sh $O
  one display_canvas_ab sh tests/host/display_canvas_ab_test.sh )
( unset X0X_S1C X0X_SYNTHONE_PATCH X0X_HOST_DEFS
  one default-readout-clear env SMC_UI_OUT=$O sh tests/host/ui_readout_clear_test.sh
  one default-page-wrong env SMC_UI_OUT=$O sh tests/host/ui_page_wrong_6f0cd654_test.sh
  one default-brk-slices env SMC_UI_OUT=$O sh tests/host/ui_break_seq_page0_help_slices_test.sh
  one default-chance env SMC_UI_OUT=$O sh tests/host/ui_chance_framebuffer_test.sh )
echo DONE >> $T/summary.txt
