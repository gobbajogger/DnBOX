#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
set -eu
cd "$(dirname "$0")/../.."
out=${SMC_UI_OUT:-build/host/open-grid-layout}
DNBOX_FWUI_CAPTURE_PALETTE=dark SMC_UI_OUT="$out/dark" \
    SMC_UI_TEST_FILE=tests/host/ui_open_grid_layout_test.c sh tests/host/smc_ui_test.sh
mkdir -p "$out/light"
DNBOX_FWUI_CAPTURE_PALETTE=light SMC_UI_SHOTS="$out/light" "$out/dark/test"
