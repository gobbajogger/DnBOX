#!/bin/bash
set -euo pipefail
d=$(cd "$(dirname "$0")"&&pwd); cd "$d/src"
flags="$(sed -E 's/-DDNBOX_DIAG_(NATIVE_BLE_VIRTUAL|NATIVE_BLE|PERMANENT_COPY)=1//g' "$d/flags")"
for e in 0 1; do
 pids=()
 for t in 0 1;do
   (
    name="$d/host-$e-$t"
    cc -std=c11 -O2 -fno-fast-math -ffp-contract=off -ffunction-sections -fdata-sections -DX0X_HOST=1 -DX0X_S1C=1 -DDNBOX_S1_906_BREAK1_SIZE=0x10000u -DDNBOX_S1_906_BREAK2_SIZE=0xD000u -DDNBOX_S1_SKIP_FIXED=1 -DDNBOX_S1_WORK_SPLIT=1 -DDNBOX_S1_LAZY_PEER=1 -DDNBOX_S1_SPLIT_START=2 -DS1C_SPLIT_SPAN=256u $flags -DDNBOX_TEST_S1_DIRECTED_LIVE_EDITS="$e" -DDNBOX_DIAG_S1_GENERIC_OUTLINE_KR="$t" -Ifirmware/src -include firmware/src/dsp/s1c/s1c_config.h "$d/check.c" firmware/src/app/s1c_part.c firmware/src/dsp/s1pack/s1pack.c firmware/src/dsp/s1c/s1c_front.c firmware/src/dsp/s1c/s1u.c -Wl,--gc-sections -lm -o "$name" >"$name.build" 2>&1 || { tail -30 "$name.build";exit 1; }
    "$name" "$d/s1-906.pack" /dev/stdout 2>"$name.log" |sha256sum >"$name.sha"
   ) & pids+=("$!")
 done
 for p in "${pids[@]}";do wait "$p";done
 cmp "$d/host-$e-0.sha" "$d/host-$e-1.sha"
 cat "$d/host-$e-1.log" "$d/host-$e-1.sha"
done
