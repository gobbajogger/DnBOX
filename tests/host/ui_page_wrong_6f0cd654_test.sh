#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
set -eu
cd "$(dirname "$0")/../.."
SMC_UI_TEST_FILE=tests/host/ui_page_wrong_6f0cd654_test.c \
SMC_UI_OUT=${SMC_UI_OUT:-build/host/page-wrong-6f0cd654} \
sh tests/host/smc_ui_test.sh
