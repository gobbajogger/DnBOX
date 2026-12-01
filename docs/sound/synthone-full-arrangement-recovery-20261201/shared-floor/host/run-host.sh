#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
cc=${CC:-cc}
flags=(-O2 -std=c11 -Wall -Wextra -Werror -Wno-unused-function -ffp-contract=off -fno-fast-math -DX0X_HOST)
for model in 0 1; do
for flag in 0 1; do
    "$cc" "${flags[@]}" -DMODEL_R3=$model -DDNBOX_DIAG_NATIVE_EXP_FLOOR=$flag -Ibase -DROLE=original -c wrapper.c -o "$d/ref.o"
    for role in candidate mutant; do
        "$cc" "${flags[@]}" -DMODEL_R3=$model -DDNBOX_DIAG_NATIVE_EXP_FLOOR=$flag -I"$role" -DROLE=candidate -c wrapper.c -o "$d/new.o"
        "$cc" "${flags[@]}" raw_floor_test.c "$d/ref.o" "$d/new.o" -lm -o "$d/test"
        if [[ $role == mutant && $flag == 1 && $model == 1 ]]; then
            if "$d/test" > "$d/log" 2>&1; then exit 2; fi
            grep -Fx 'input=80000000 oracle=00000000 old=00000000 new=80000000' "$d/log"
        elif [[ $role == candidate && $flag == 1 && $model == 1 ]]; then
            "$d/test" "$@"
        else
            "$d/test"
        fi
    done
done
done
