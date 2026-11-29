#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
src=$(realpath "${1:?composed firmware source}")
w=${JIELI_TOOLCHAIN:?toolchain root}/pi32v2
obj=$(mktemp)
trap 'rm -f "$obj"' EXIT
"$w/bin/clang" -target pi32v2 -mcpu=r3 -isystem "$w/include" -I"$src/firmware/src/dsp/s1c" -DX0X_S1C=1 -DDNBOX_S1_WORK_SPLIT=1 -DDNBOX_S1_SPLIT_START=1 -DS1C_SPLIT_SPAN=112u -c "$here/worker-layout.c" -o "$obj"
"$w/bin/nm" -S "$obj" | python3 -c 'import sys; [print(a[-1],int(a[1],16)-1) for l in sys.stdin for a in [l.split()] if len(a)==4]'
