#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
# Retain the grid test entry point, with full Clip Keys/Grid LCD coverage.
set -eu
cd "$(dirname "$0")/../.."
OUT=${SMC_UI_OUT:-build/host/actual-clip-grid}
CK_CANVAS_OUT="$OUT" sh tests/host/ui_clip_canvas_test.sh
for png in "$OUT/tape"/dark-clip-grid-*.png; do
    name=${png##*/dark-}
    cp "$png" "$OUT/$name"
done
