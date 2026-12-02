#!/bin/sh
# Run listed tests against HEAD source (firmware only reverted from the saved patch), then restore.
set -u
B=/workspace/fw-ux-runs/fix-onego/impl-check/backup
T=/workspace/fw-ux-runs/fix-onego/impl-check/tests/head; mkdir -p $T; : > $T/summary.txt
cd /workspace/fw-ux
git diff > $B/fix2.patch
cp firmware/src/app/ui.c $B/ui.c.fix; cp firmware/src/app/ui_break_layout_controls.h $B/ublc.h.fix
git apply -R --include='firmware/*' $B/fix2.patch || exit 1
export X0X_S1C=1 X0X_SYNTHONE_PATCH=1 X0X_HOST_DEFS="-DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1"
for t in night_ui smc_caption_geometry chicago_presentation song_actions break_held_edit_journey chicago_adsr_graph; do
  env SMC_UI_OUT=$T/o-$t sh tests/host/${t}_test.sh > $T/$t.log 2>&1; echo "$t rc=$? $(grep -E 'FAIL|PASS' $T/$t.log | tail -1)" >> $T/summary.txt
done
git apply --include='firmware/*' $B/fix2.patch
cmp firmware/src/app/ui.c $B/ui.c.fix && cmp firmware/src/app/ui_break_layout_controls.h $B/ublc.h.fix && echo RESTORED >> $T/summary.txt
