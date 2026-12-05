#!/bin/bash
set -euo pipefail
d=$(realpath "${DNBOX_RECOVERY_LAB:-/tmp/dnbox-room-native}")
l="$d/legacy-route-lab"
b="$l/source/build/lane-legacy-room"
export LD_LIBRARY_PATH="$d/alsa/lib:${LD_LIBRARY_PATH:-}"
export FM1_STRICT=1 FM1_NO_SKIP=1 FM1_BENCH_KEYS='8250:SEQ PLAY,8300:SEQ PLAY^'
export FM1_USB_SEND='9100:913058;9100:923058;9103:913458;9103:923458;9106:913758;9106:923758;9109:913b58;9109:923b58;9112:913e58;9112:923e58;9115:914158;9115:924158'
run() (
    local order=$1 o="$l/natural-profile/$1"
    test ! -e "$o"
    DNBOX_STAGE_NATIVE=0 python3 -B "$d/fixture/stage.py" "$b/x0x-smk37.fwsc" "$d/fixture/$order.objects" "$o" >"$l/natural-profile/$order.stage"
    cd "$o"; mkdir -p work; sha256sum flash.bin > original.sha
    "$d/llvm/bin/llvm-nm" -S "$b/smk37/x0x.elf" >symbols
    local watches
    watches="$(awk '$NF=="eng_c1_mask"||$NF=="eng_stage"||$NF=="eng_job_arg"||$NF=="eng_c1_next"{print $1}' symbols |paste -sd,)"
    test -n "$watches"
    export FM1_DNBOX_ROUTE_TRACE="$PWD/route.trace:$watches"
    export FM1_TPROF="$PWD/pc.tsv,9129,9164" FM1_DUMPRAM="$PWD/ram" FM1_DNBOX_PCM="$PWD/pcm.raw"
    "$d/emu/target/release/fm1-live" --fwsc run.fwsc --flash flash.bin --mhz 360 --shot 9250 --usb --lcd-only >run.log 2>&1
    sha256sum -c original.sha
    test -s pc.tsv
    grep -q 'flash: 0 erases / programs' run.log
)
mkdir -p "$l/natural-profile"
run 867-900 & a=$!
run 900-867 & b=$!
wait "$a"; wait "$b"
