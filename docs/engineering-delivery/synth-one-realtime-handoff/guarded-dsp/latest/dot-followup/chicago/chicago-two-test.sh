#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
d="$PWD"
cd base
for opt in 0 2; do
 cc -std=c99 -O"$opt" -Wall -Wextra -Werror -fno-fast-math -ffp-contract=off -DDNBOX_DIAG_CHICAGO_SPARSE=1 -DDNBOX_DIAG_CHICAGO_TWO_MASTER=1 -DDNBOX_TEST_CHICAGO_TWO_MASTER=1 -Iexperiments/original_synth -Ifirmware/src/app "$d/chicago-two-test.c" experiments/original_synth/chicago_mp4.c -lm -o "$d/chicago-two-test"
 "$d/chicago-two-test"
done
