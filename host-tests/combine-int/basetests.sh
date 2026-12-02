#!/bin/sh
# $1 = tree dir, $2 = tag. Integration-only baseline of the tests that fail on the combined tree.
T=/workspace/fw-ux-runs/combine-int/tests-$2; mkdir -p $T; : > $T/summary.txt
cd $1; O=/tmp/cmb-b-$2
one() { n=$1; shift; rm -rf $O; mkdir -p $O; "$@" > $T/$n.log 2>&1; rc=$?; echo "$n rc=$rc $(grep -E 'FAIL|PASS' $T/$n.log | tail -1 | cut -c1-140)" >> $T/summary.txt; rm -rf $O; }
export X0X_S1C=1 X0X_SYNTHONE_PATCH=1 X0X_HOST_DEFS="-DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1"
one composed-ui-identity env SMC_UI_TEST_FILE=tests/host/composed_ui_identity_test.c SMC_UI_OUT=$O sh tests/host/smc_ui_test.sh
one ui-synthone-patch-compact env SMC_UI_TEST_FILE=tests/host/ui_synthone_patch_test.c SMC_UI_OUT=$O sh tests/host/smc_ui_test.sh
one chicago-readout env SMC_UI_OUT=$O sh tests/host/chicago_readout_test.sh
one selected-adsr-readout env SMC_UI_TEST_FILE=tests/host/ui_selected_adsr_readout_test.c SMC_UI_OUT=$O sh tests/host/smc_ui_test.sh
one ui_seq_piano_roll env SMC_UI_OUT=$O sh tests/host/ui_seq_piano_roll_test.sh $O
one display_canvas_ab sh tests/host/display_canvas_ab_test.sh
echo DONE >> $T/summary.txt
