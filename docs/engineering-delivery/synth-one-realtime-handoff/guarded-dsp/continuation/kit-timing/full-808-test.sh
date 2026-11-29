#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
D=$(mktemp -d)
trap 'rm -rf -- "$D"' EXIT
S=$PWD/source/firmware/src
grep -oE '\bdrum808_[a-zA-Z_0-9]+\(' "$S/dsp/drum808.h" | cut -d'(' -f1 | sort -u | awk '{print "#define "$1" ref_"$1}' > "$D/rename.h"
echo "#define drum808_quiet ref_drum808_quiet" >> "$D/rename.h"
sed -E 's@"../../hal/fm_mac.h"@"fm_mac.h"@;s@"../x0x_cold.h"@"x0x_cold.h"@' drum808-original.c > "$D/ref.c"
for opt in 0 2; do
 F=(-std=c99 -O"$opt" -ffp-contract=off -fno-fast-math -DX0X_HOST -DX0X_DIAG_DISABLE_LOAD_GUARD=1 -I"$S" -I"$S/dsp" -I"$S/../hal")
 cc "${F[@]}" -include "$D/rename.h" -c "$D/ref.c" -o "$D/ref.o"
 cc "${F[@]}" -DDNBOX_DIAG_D8_SHAPER_EXACT=1 -c "$S/dsp/drum808.c" -o "$D/test.o"
 cc "${F[@]}" full-808-test.c "$D/ref.o" "$D/test.o" "$S/dsp/x0x_param.c" -lm -o "$D/test"
 "$D/test"
done
