#!/usr/bin/env bash
set -eu
T=/tmp/dn-real; B=$T/src; V=$T/src-s1new; M=$(mktemp -d); trap 'rm -rf "$M"' EXIT
cd "$B"
a=(-DDNBOX_S1_SKIP_FIXED=1 -DDNBOX_S1_LAZY_PEER=1 -O2 -std=c11 -DX0X_HOST -DDNBOX_S1_WORK_SPLIT=1 -DDNBOX_S1_SPLIT_START=2 -DS1C_SPLIT_SPAN=256u -DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1 -DDNBOX_S1_PHASE_ABI=1 -ffp-contract=off -fno-fast-math -ffunction-sections -fdata-sections -Ifirmware/src -Ifirmware/src/dsp -Ifirmware/src/dsp/s1c -Ifirmware/src/app)
cu="$V/firmware/src/dsp/s1c"
a+=(-DDNBOX_S1_COMMIT_TILE=1 -DDNBOX_S1_COMMIT_TEST=1 -DDNBOX_S1_SPLIT_RNG=1 -DDNBOX_S1_RNG_PREFILL=1 -DDNBOX_S1_PREFILL_LOWER=1 -DDNBOX_S1_LAZY_SLOT_A=1 -DDNBOX_S1_PHASE_CACHE=1)
cc "${a[@]}" -c "$cu/s1u.c" -o "$M/cu.o"
cc "${a[@]}" -DDNBOX_S1_FIXED_CRUSH=1 -DDNBOX_S1_LP_EXACT=1  -c "$cu/s1c.c" -o "$M/cc.o"
nm -g --defined-only "$M/cu.o" "$M/cc.o" | awk 'NF==3{print $3,"candidate_"$3}' | sort -u >"$M/names"
for o in "$M/cu.o" "$M/cc.o";do objcopy --redefine-syms "$M/names" "$o";done
cc "${a[@]}" "$T/check-s1-serial.c" "$M/cu.o" "$M/cc.o" firmware/src/app/s1c_part.c firmware/src/dsp/s1c/{s1c,s1u,s1c_front}.c firmware/src/dsp/s1pack/s1pack.c -pthread -lm -Wl,--gc-sections -DDNBOX_S1_COMMIT_TILE=1 -DDNBOX_S1_COMMIT_TEST=1 -DDNBOX_S1_SPLIT_RNG=1 -DDNBOX_S1_RNG_PREFILL=1 -DDNBOX_S1_PREFILL_LOWER=1 -DDNBOX_S1_LAZY_SLOT_A=1 -DDNBOX_S1_PHASE_CACHE=1 -o "$M/check"
"$M/check" "$B/build/smk37/fdata.img"
