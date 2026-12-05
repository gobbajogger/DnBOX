#!/bin/bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
f="$d/fixture"
mkdir -p "$d/host-proof"
declare -a combo=(base osc wet both)
run() (
 local tree=$1 mode=$2 e=$3
 shift 3
 cd "$d/$tree"
 set -o pipefail
 dst="$d/host-proof/$mode-$e"
 flags=$(sed -e 's/-DDNBOX_DIAG_S1_INTEDGE=1//g' "$f/generic-outline-flags.txt")
 cc -std=c11 -O2 -fno-fast-math -ffp-contract=off -ffunction-sections -fdata-sections -DX0X_HOST=1 -DX0X_S1C=1   -DDNBOX_S1_906_BREAK1_SIZE=0x10000u -DDNBOX_S1_906_BREAK2_SIZE=0xD000u -DDNBOX_S1_SKIP_FIXED=1   -DDNBOX_S1_WORK_SPLIT=1 -DDNBOX_S1_LAZY_PEER=1 -DDNBOX_S1_SPLIT_START=2 -DS1C_SPLIT_SPAN=256u   $flags -DDNBOX_TEST_S1_DIRECTED_LIVE_EDITS="$e" "$@"   -Ifirmware/src -include firmware/src/dsp/s1c/s1c_config.h "$f/check-intedge.c"   firmware/src/app/s1c_part.c firmware/src/dsp/s1pack/s1pack.c firmware/src/dsp/s1c/s1c_front.c firmware/src/dsp/s1c/s1u.c -Wl,--gc-sections -lm -o "$dst"
 "$dst" "$f/s1-906.pack" /dev/stdout 2>"$dst.log" | sha256sum >"$dst.sha"
)
for e in 0 1; do
 run base base "$e" & a=$!
 run stacked osc "$e" -DDNBOX_DIAG_S1_INTEDGE=1 -DDNBOX_OBSERVE_RESTORED_EDGE=1 & b=$!
 run stacked wet "$e" -DDNBOX_DIAG_S1_WET_DEPENDENCY_GATE=1 -DWET_ROUTE_ASSERT=1 & c=$!
 run stacked both "$e" -DDNBOX_DIAG_S1_INTEDGE=1 -DDNBOX_OBSERVE_RESTORED_EDGE=1 -DDNBOX_DIAG_S1_WET_DEPENDENCY_GATE=1 -DWET_ROUTE_ASSERT=1 & j=$!
 for p in "$a" "$b" "$c" "$j"; do wait "$p"; done
 for m in osc wet both; do cmp "$d/host-proof/"{base,"$m"}-"$e.sha"; done
 cat "$d/host-proof/both-$e.sha"
done
