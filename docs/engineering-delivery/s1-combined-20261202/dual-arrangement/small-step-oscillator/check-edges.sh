#!/bin/bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
cd "$d"
sed -n '/^static inline.* float blep(/,/^static inline.* void morph_decode(/{ /^static inline.* void morph_decode(/d; p; }' "$1/firmware/src/dsp/s1c/s1c.c" > osc-body.inc
for o in 0 2; do
 cc -O"$o" -ffp-contract=off -fno-fast-math -DX0X_HOST -DDNBOX_DIAG_S1_BLEP_KIND0=1 -DDNBOX_DIAG_S1_BLEP_KIND12=1 edges.c -lm -o "edges-O$o"
 "./edges-O$o"
done
