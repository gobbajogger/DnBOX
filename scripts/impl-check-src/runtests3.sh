#!/bin/sh
# recap2 pass: readout / list-footer tests plus runtests.sh / runtests2.sh sets
T=/workspace/fw-ux-runs/fix-onego/impl-check/tests/$1; mkdir -p $T; : > $T/summary.txt
cd /workspace/fw-ux
one() { n=$1; shift; "$@" > $T/$n.log 2>&1; echo "$n rc=$? $(grep -E 'FAIL|PASS' $T/$n.log | tail -1)" >> $T/summary.txt; }
( export X0X_S1C=1 X0X_SYNTHONE_PATCH=1 X0X_HOST_DEFS="-DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1"
  one readout-clear env SMC_UI_OUT=$T/o-rc sh tests/host/ui_readout_clear_test.sh
  one chicago-readout env SMC_UI_OUT=$T/o-chr sh tests/host/chicago_readout_test.sh
  one selected-adsr-readout env SMC_UI_TEST_FILE=tests/host/ui_selected_adsr_readout_test.c SMC_UI_OUT=$T/o-sar sh tests/host/smc_ui_test.sh )
( unset X0X_S1C X0X_SYNTHONE_PATCH X0X_HOST_DEFS
  one default-readout-clear env SMC_UI_OUT=$T/o-drc sh tests/host/ui_readout_clear_test.sh )
echo DONE >> $T/summary.txt
