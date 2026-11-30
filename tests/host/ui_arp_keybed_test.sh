#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
# Actual SMK physical-key FIFO, UI routing, arp hooks and saved project block.
set -eu
cd "$(dirname "$0")/../.."
export X0X_S1C=1 X0X_SYNTHONE_PATCH=1
X0X_LIVE_TEST_OUT=${1:-build/host/ui-arp-keybed} \
X0X_LIVE_CASES=tests/host/ui_arp_keybed_cases.inc \
X0X_LIVE_EXTRA_FLAGS='-DX0X_REC_KEY_TEST=1 -DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1 -DX0X_ARP_HOOKS=1' \
X0X_REC_KEY_TEST=1 sh tests/host/freeplay_live_keys_test.sh
