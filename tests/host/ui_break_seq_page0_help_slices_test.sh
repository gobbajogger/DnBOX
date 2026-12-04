#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
set -eu
cd "$(dirname "$0")/../.."
SMC_UI_TEST_FILE=tests/host/ui_break_seq_page0_help_slices_test.c \
SMC_UI_OUT=${SMC_UI_OUT:-build/host/break-seq-page0-help-slices} \
sh tests/host/smc_ui_test.sh
