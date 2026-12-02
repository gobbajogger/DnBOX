#!/bin/bash
set -euo pipefail
f="$1/firmware/src/dsp/s1c/s1c.c"
sed -n '/^static inline.* float blep(/,/^static inline.* void morph_decode(/{ /^static inline.* void morph_decode(/d; p; }' "$f" > osc-body-int.inc
sed -n '/^static inline.* float shape_morph_plain(int k, float f, float t)$/,/^static inline.* float morph_body(/{ /^static inline.* float morph_body(/d; p; }' "$f" > int-edge.inc
for o in 0 2; do
 cc -O"$o" -ffp-contract=off -fno-fast-math -DX0X_HOST -DDNBOX_DIAG_S1_BLEP_KIND0=1 -DDNBOX_DIAG_S1_EDGEFREE=1 -DDNBOX_DIAG_S1_INTEDGE=1 -DDNBOX_DIAG_S1_INTEDGE_SQUARE=1 intedge-check.c -lm -o "intedge-O$o"
 "./intedge-O$o"
done
