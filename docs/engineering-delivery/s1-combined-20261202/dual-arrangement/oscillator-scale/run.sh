#!/bin/sh
set -eu
CFLAGS="-O3 -ffp-contract=off -fno-fast-math"
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
cc $CFLAGS -DBROKEN triangle.c triangle_check.c -o "$d/tri-red"
if "$d/tri-red"; then exit 90; fi
sed 's/triangle_candidate/triangle_scaled_compare/g' triangle_check.c > "$d/scaled.c"
sed 's/triangle_reference/pulse_saw_reference/g;s/triangle_candidate/pulse_saw_scaled_compare/g;s/triangle\/pulse-morph/pulse\/saw-morph/g' triangle_check.c > "$d/saw.c"
cc $CFLAGS kernel.c check.c -o "$d/q32"
cc $CFLAGS triangle.c "$d/scaled.c" -o "$d/tri"
cc $CFLAGS triangle.c "$d/saw.c" -o "$d/saw"
for f in q32 tri saw; do "$d/$f" "$@"; done
