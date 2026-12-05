#!/bin/bash
set -euo pipefail
d=${1:-/tmp/dnbox-osc-audit}
test -n "$d"
test -f "$d/fixture/s1-906.pack"
cd "$d/base"
f="$d/fixture"
task=${2:-meter}
cc -std=c11 -O2 -fno-fast-math -ffp-contract=off -ffunction-sections -fdata-sections  -DX0X_HOST=1 -DX0X_S1C=1 -DDNBOX_S1_906_BREAK1_SIZE=0x10000u -DDNBOX_S1_906_BREAK2_SIZE=0xD000u  -DDNBOX_S1_SKIP_FIXED=1 -DDNBOX_S1_WORK_SPLIT=1 -DDNBOX_S1_LAZY_PEER=1 -DDNBOX_S1_SPLIT_START=2 -DS1C_SPLIT_SPAN=256u  $(cat "$f/generic-outline-flags.txt") -Ifirmware/src -include firmware/src/dsp/s1c/s1c_config.h "$f/$task.c"  firmware/src/app/s1c_part.c firmware/src/dsp/s1pack/s1pack.c firmware/src/dsp/s1c/s1c_front.c firmware/src/dsp/s1c/s1u.c -Wl,--gc-sections -lm -o "$d/$task" > "$d/build-$task.log" 2>&1
"$d/$task" "$f/s1-906.pack" /dev/stdout 2>"$d/$task.log" | sha256sum > "$d/$task.sha"
