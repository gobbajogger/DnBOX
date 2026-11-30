#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
# Compile the actual ALNK ISR with a modeled TIMER4, pending bit, and half bit.
set -eu
cd "$(dirname "$0")/../.."
test_out=$(mktemp -d "${TMPDIR:-/tmp}/dnbox-alnk-xrun.XXXXXX")
trap 'rm -rf "$test_out"' EXIT HUP INT TERM
awk '
    /^#define (HALF_FRAMES|HALF_WORDS|HALF_DMA_TICKS) / {print}
    / static void fm1_audio_irq_body\(void\)$/ {body=1}
    /^void fm1_alnk0_irq\(void\)/ {body=1}
    body {print}
    body && /^}/ {body=0}
' firmware/src/app/main_fm1.c > "$test_out/alnk_irq.inc"
"${CC:-cc}" -std=c11 -O2 -Wall -Wextra -Werror -I"$test_out" \
    tests/host/alnk_dma_xrun_test.c -o "$test_out/alnk_dma_xrun_test"
"$test_out/alnk_dma_xrun_test"
