#!/bin/sh
# usage: run.sh outdir
set -u
OUT=$1; mkdir -p "$OUT"; OUT=$(cd "$OUT"&&pwd)
cd /workspace/fw-ux
export X0X_S1C=1 X0X_SYNTHONE_PATCH=1 X0X_HOST_DEFS="-DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1"
SMC_UI_TEST_FILE=/workspace/fw-ux-runs/fix-onego/impl-check/src/paint.c SMC_UI_OUT="$OUT" sh tests/host/smc_ui_test.sh > "$OUT/run.log" 2>&1
echo rc=$?; tail -3 "$OUT/run.log"
