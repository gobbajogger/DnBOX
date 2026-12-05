#!/bin/bash
set -euo pipefail
f="$1/firmware/src/dsp/s1c/s1c.c"
{
 grep -F 'uint32_t ph_inc_bounded(float dt)' "$f" |sed -e 's/S1_NOKR_LOCAL_INLINE/inline/'
 grep -F 'uint32_t reuse_sub_step(uint32_t fm_step)' "$f"
} >phase-helper.inc
cc -std=c11 -O2 -Wall -Werror -fno-fast-math -ffp-contract=off quotient-check.c -o quotient-check
./quotient-check
