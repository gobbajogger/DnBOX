#!/bin/bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
base=$(realpath "${1:?matching source tree for host headers and tools}")
cd "$base"
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
opt=${OPT:--O2}
a=(-DDNBOX_S1_SKIP_FIXED=1 -DDNBOX_S1_LAZY_PEER=1 "$opt" -std=c11 -DX0X_HOST -DDNBOX_S1_PHASE_ABI=1 -DDNBOX_S1_WORK_SPLIT=1 "-DDNBOX_S1_SPLIT_START=${WORK_SPLIT_START:-2}" "-DS1C_SPLIT_SPAN=${WORK_TILE:-256}u" -DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1 -ffp-contract=off -fno-fast-math -ffunction-sections -fdata-sections -Ifirmware/src -Ifirmware/src/dsp -Ifirmware/src/dsp/s1c -Ifirmware/src/app)
sed -e '/^void s1c_render/i unsigned s1c_lfo_tape_ticks;' -e '/^            lower_at=f; lower_end=f+count;/a\            s1c_lfo_tape_ticks += count;' "$d/variant.c" >"$T/variant.c"
cc "${a[@]}" -c "$d/s1u.c" -o "$T/cu.o"
cc "${a[@]}" -DDNBOX_S1_COMMIT_TILE=1 -DDNBOX_S1_COMMIT_TEST=1 -DDNBOX_S1_SPLIT_RNG=1 -DDNBOX_S1_RNG_PREFILL=1 -DDNBOX_S1_PHASE_CACHE=1 -DDNBOX_S1_PREFILL_LOWER=1 -c "$T/variant.c" -o "$T/cc.o"
nm -g --defined-only "$T/cu.o" "$T/cc.o" | awk 'NF==3{print $3,"candidate_"$3}' | sort -u >"$T/names"
for o in "$T/cu.o" "$T/cc.o";do objcopy --redefine-syms "$T/names" "$o";done
cc "${a[@]}" "$d/check-ring.c" "$T/cu.o" "$T/cc.o" firmware/src/app/s1c_part.c "$d/base.c" "$d/s1u.c" firmware/src/dsp/s1c/s1c_front.c firmware/src/dsp/s1pack/s1pack.c -pthread -lm -Wl,--gc-sections -o "$T/check"
PYTHONDONTWRITEBYTECODE=1 python3 tools/pack_synthone_factory.py "$T/s1.pack"
"$T/check" "$T/s1.pack"
