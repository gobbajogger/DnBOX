#!/bin/bash
set -euo pipefail
d="$(cd "$(dirname "$0")" && pwd)"
case "$1" in
stock) fw=9ef4baa18538eaf496dc64e21c7263c4fd6a2130df2b87890dc02a0e0b99e956; witness=381,16388952662,16422351315;;
candidate) fw=ae7b2b36af30a11994f4cf8c0bc0a3d1196b6ca390ef35c7c030e434a66dce84; witness=381,16388955137,16422384402;;
*) exit 2;;
esac
arm=$1 mode=$2
case "$mode" in dsp-off|dsp-on) ;; *) exit 2;; esac
runner="$d/emu/target/release/fm1-live-dsp-falsifier"; bin="$d/$arm-pro/x0x-smk37.fwsc"; project="$d/fixture/held-867.objects"
printf '%s  %s\n' "$fw" "$bin" 880582f08656213fd65cb9140b98e8cbc9f07b1dade947449d619e1dbb336e93 "$project" | sha256sum -c
out="$d/replay-$arm-$mode"
mkdir -m700 "$out"; mkdir -m700 "$out/work"; cd "$out"
export LD_LIBRARY_PATH="$d/alsa/lib" PYTHONPATH="$d/src/tools"
python3 -B "$d/fixture/stage.py" "$bin" "$project" "$out" >stage.txt
sha256sum flash.bin > original.sha
export FM1_DNBOX_ABUF=01c484cc FM1_STRICT=1 FM1_NO_SKIP=1 FM1_DNBOX_CALLBACKS=1
export FM1_DNBOX_DMA_TRACE="$out/dma.jsonl" FM1_DUMPRAM="$out/ram" FM1_DNBOX_PCM="$out/pcm.raw"
unset FM1_DNBOX_STAGE_WINDOW FM1_DNBOX_ARP_ONSET_STAGE
export FM1_DNBOX_STAGE_WINDOW="$witness" FM1_DNBOX_XIP_WINDOW="$witness" FM1_DNBOX_PEER_BUDGET="$witness"
unset FM1_DNBOX_TEST_SHAPER_IDLE_SKIP
if [[ "$mode" == dsp-on ]]; then export FM1_DNBOX_TEST_SHAPER_IDLE_SKIP=1; fi
export FM1_BENCH_KEYS='3550:SEQ PLAY,3600:SEQ PLAY^'
export FM1_USB_SEND='4400:913058;4400:923058;4403:913458;4403:923458;4406:913758;4406:923758;4409:913b58;4409:923b58;4412:913e58;4412:923e58;4415:914158;4415:924158'
printf '%s\n%s\n' "$FM1_BENCH_KEYS" "$FM1_USB_SEND" > tape.txt
"$runner" --fwsc run.fwsc --flash flash.bin --mhz 360 --shot 6500 --usb --lcd-only >run.log 2>&1
sha256sum -c original.sha
grep -q '^dnbox-callback,' run.log
grep -q '^dnbox-onset-stage,' run.log
grep -q '^dnbox-xip-miss,' run.log
grep -q '^dnbox-peer-budget,enter,' run.log
grep -q '^dnbox-peer-budget,leave,' run.log
if [[ "$arm/$mode" == candidate/dsp-on ]]; then grep -q '^dnbox-peer-dsp-recurrence,.*,1$' run.log; fi
