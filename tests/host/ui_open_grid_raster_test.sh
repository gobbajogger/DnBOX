#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
set -eu
cd "$(dirname "$0")/../.."
export SMC_UI_TEST_FILE=tests/host/ui_open_grid_raster_test.c
export SMC_UI_OUT=${SMC_UI_OUT:-build/host/ui-open-grid-raster}
export X0X_HOST_DEFS="${X0X_HOST_DEFS:-} -DX0X_UI_SMALL_CANVAS=1 -DX0X_CANVAS_TAPE=1 -DX0X_CANVAS_TAPE_FINAL=1 -DDNBOX_UI_TAPE_THIN_RASTER=1 -DDNBOX_UI_TAPE_DMA_OVERLAY=1"
exec sh tests/host/smc_ui_test.sh
