#!/bin/bash
set -euo pipefail
d="$(cd "$(dirname "$0")" && pwd)"
arm="$1"; lane="$2"
case "$arm" in
stock) fw=9ef4baa18538eaf496dc64e21c7263c4fd6a2130df2b87890dc02a0e0b99e956;;
fused) fw=a883341ee0b971656b4d18a33dfa7d49799847924bf6cfd7b922ad648ee520f0;;
*) exit 2;;
esac
case "$lane" in
867) A=91; B=92; project_hash=880582f08656213fd65cb9140b98e8cbc9f07b1dade947449d619e1dbb336e93;;
900) A=92; B=91; project_hash=30fe84a296a60abde2bee22c4ea946baeff9a1b15a039a025fa6400847ba0757;;
*) exit 2;;
esac
runner="$d/emu/target/release/fm1-live-held-op"; bin="$d/$arm-pro/x0x-smk37.fwsc"; project="$d/fixture/held-$lane.objects"
printf '%s  %s\n' "$fw" "$bin" "$project_hash" "$project" | sha256sum -c
[[ "$lane" == 867 ]] || exit 2
case "$arm" in
stock) witness=325,13113463580,13146864413;;
fused) witness=325,13113453323,13146890905;;
esac
out="$d/replay-$arm-fused-peer-rebuilt-op-$lane"
mkdir -m700 "$out"; mkdir -m700 "$out/work"; cd "$out"
unset FM1_DNBOX_STAGE_WINDOW FM1_DNBOX_ARP_ONSET_STAGE FM1_DNBOX_909_POLICY FM1_DNBOX_909_INTERVENTION FM1_DNBOX_OP_WINDOW FM1_DNBOX_PEER_BUDGET FM1_DNBOX_XIP_WINDOW FM1_DNBOX_HEAVY_OP FM1_DNBOX_TEST_SHAPER_IDLE FM1_DNBOX_TEST_SHAPER_IDLE_SKIP
export FM1_DNBOX_OP_WINDOW="$witness" FM1_DNBOX_XIP_WINDOW="$witness"
export LD_LIBRARY_PATH="$d/alsa/lib" PYTHONPATH="$d/src/tools"
python3 -B "$d/fixture/stage.py" "$bin" "$project" "$out" >stage.txt
sha256sum flash.bin > original.sha
export FM1_DNBOX_ABUF=01c484cc FM1_STRICT=1 FM1_NO_SKIP=1 FM1_DNBOX_CALLBACKS=1
export FM1_DNBOX_DMA_TRACE="$out/dma.jsonl" FM1_DUMPRAM="$out/ram" FM1_DNBOX_PCM="$out/pcm.raw"
export FM1_BENCH_KEYS='3550:SEQ PLAY,3600:SEQ PLAY^'
export FM1_USB_SEND="4400:${A}3058;4400:${B}3058;4403:${A}3458;4403:${B}3458;4406:${A}3758;4406:${B}3758;4409:${A}3b58;4409:${B}3b58;4412:${A}3e58;4412:${B}3e58;4415:${A}4158;4415:${B}4158"
printf '%s\n%s\n' "$FM1_BENCH_KEYS" "$FM1_USB_SEND" > tape.txt
"$runner" --fwsc run.fwsc --flash flash.bin --mhz 360 --shot 5200 --usb --lcd-only >run.log 2>&1
sha256sum -c original.sha
grep -q '^dnbox-callback,' run.log
