#!/bin/sh
# usage: runtests.sh tag   (runs relevant host UI tests sequentially; S1C product host)
T=/workspace/fw-ux-runs/fix-onego/impl-check/tests/$1; mkdir -p $T
cd /workspace/fw-ux
export X0X_S1C=1 X0X_SYNTHONE_PATCH=1 X0X_HOST_DEFS="-DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1"
one() { n=$1; shift; "$@" > $T/$n.log 2>&1; echo "$n rc=$? $(grep -E 'FAIL|PASS' $T/$n.log | tail -1)" >> $T/summary.txt; }
: > $T/summary.txt
one page-wrong env SMC_UI_OUT=$T/o-pw sh tests/host/ui_page_wrong_6f0cd654_test.sh
one brk-slices env SMC_UI_OUT=$T/o-sl sh tests/host/ui_break_seq_page0_help_slices_test.sh
one chance env SMC_UI_OUT=$T/o-ch sh tests/host/ui_chance_framebuffer_test.sh
for t in break_rate break_family_layout_probe break_outline_snapshot break_context_label break_held_edit_journey chicago_adsr_graph chicago_presentation smc_ui smc_ui_popup smc_ui_bounds night_ui play_question_ui matrix_knob_caption song_actions smc_mixer_page smc_caption_geometry ui_overlay_battery ui_toast_battery ui_shared_parameter_panel; do
  one $t env SMC_UI_OUT=$T/o-$t sh tests/host/${t}_test.sh
done
one composed-ui-identity env SMC_UI_TEST_FILE=tests/host/composed_ui_identity_test.c SMC_UI_OUT=$T/o-cui sh tests/host/smc_ui_test.sh
one smc-strip-words env SMC_UI_TEST_FILE=tests/host/smc_strip_words_test.c SMC_UI_OUT=$T/o-ssw sh tests/host/smc_ui_test.sh
one break-seq-phase env SMC_UI_TEST_FILE=tests/ui_inventory/break_seq_phase.c SMC_UI_OUT=$T/o-bsp sh tests/host/smc_ui_test.sh
one break-seq-metadata env SMC_UI_TEST_FILE=tests/ui_inventory/break_seq_metadata.c SMC_UI_OUT=$T/o-bsm sh tests/host/smc_ui_test.sh
one original-release-ui sh tests/host/original_release_ui_test.sh $T/o-oru
echo DONE >> $T/summary.txt
