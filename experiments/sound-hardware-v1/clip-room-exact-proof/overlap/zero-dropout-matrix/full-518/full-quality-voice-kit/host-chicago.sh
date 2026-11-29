#!/usr/bin/env bash
set -euo pipefail
T=/tmp/dn-real; p=experiments/original_synth/chicago_packed.c; g="$T/src/build/smk37/gen"
CC=${CC:-cc}
cd "$T"
for o in 0 2; do
 flags=(-O"$o" -I"$g" -DX0X_CHICAGO_FAST32=1 -DX0X_CHICAGO_FOLD_RESIDUAL_MIN=1 -Wall -Wextra)
 "$CC" "${flags[@]}" -Doriginal_chicago_packed_lookup=reference -c "$T/src/$p" -o chi-base.o
 "$CC" "${flags[@]}" -DDNBOX_CHICAGO_BOOT_META=1 -c "$T/src-chicago/$p" -o chi-trial.o
 "$CC" -O"$o" -Wall -Wextra check-chicago.c chi-base.o chi-trial.o -o chi-check
 ./chi-check
done
