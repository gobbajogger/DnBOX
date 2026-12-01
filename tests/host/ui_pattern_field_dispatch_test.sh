#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
set -eu
cd "$(dirname "$0")/../.."
export SMC_UI_TEST_FILE=tests/host/ui_pattern_field_dispatch_test.c
export SMC_UI_OUT=${1:-build/host/ui-pattern-field-dispatch}
exec sh tests/host/smc_ui_test.sh
