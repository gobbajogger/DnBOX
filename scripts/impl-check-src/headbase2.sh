#!/bin/sh
# recap2: the two readout tests on HEAD firmware source, then restore the fix by file copy and cmp.
set -u
B=/workspace/fw-ux-runs/fix-onego/impl-check/backup
T=/workspace/fw-ux-runs/fix-onego/impl-check/tests/head2; mkdir -p $T; : > $T/summary.txt
cd /workspace/fw-ux
git diff > $B/fix3.patch
cp firmware/src/app/ui.c $B/ui.c.fix3; cp firmware/src/app/ui_break_layout_controls.h $B/ublc.h.fix3
git show HEAD:firmware/src/app/ui.c > firmware/src/app/ui.c
git show HEAD:firmware/src/app/ui_break_layout_controls.h > firmware/src/app/ui_break_layout_controls.h
export X0X_S1C=1 X0X_SYNTHONE_PATCH=1 X0X_HOST_DEFS="-DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1"
env SMC_UI_OUT=$T/o-chr sh tests/host/chicago_readout_test.sh > $T/chicago-readout.log 2>&1; echo "chicago-readout rc=$? $(grep -E 'FAIL|PASS' $T/chicago-readout.log | tail -1)" >> $T/summary.txt
env SMC_UI_TEST_FILE=tests/host/ui_selected_adsr_readout_test.c SMC_UI_OUT=$T/o-sar sh tests/host/smc_ui_test.sh > $T/sar.log 2>&1; echo "selected-adsr-readout rc=$? $(grep -E 'FAIL|PASS' $T/sar.log | tail -1)" >> $T/summary.txt
cp $B/ui.c.fix3 firmware/src/app/ui.c; cp $B/ublc.h.fix3 firmware/src/app/ui_break_layout_controls.h
cmp firmware/src/app/ui.c $B/ui.c.fix3 && cmp firmware/src/app/ui_break_layout_controls.h $B/ublc.h.fix3 && echo RESTORED >> $T/summary.txt
