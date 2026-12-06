#!/bin/bash
set -euo pipefail
d="$(cd "$(dirname "$0")" && pwd)"
arm="$1"; p="$2"; q="$3"
case "$p/$q" in
657/900) a=91; b=92; project_sha=912709d8543d9d45156762ac5bcafa5bfb0239931852c9068e3a2bf985a18d8b;;
900/657) a=92; b=91; project_sha=afd74bd1188313428e619f3170a2e9ffe63c0ffe95dfa1a70c13aaad9e78d5bf;;
*) exit 2;;
esac
case "$arm" in
stock) expected=9ef4baa18538eaf496dc64e21c7263c4fd6a2130df2b87890dc02a0e0b99e956;;
fused) expected=a883341ee0b971656b4d18a33dfa7d49799847924bf6cfd7b922ad648ee520f0;;
*) exit 2;;
esac
pkg="$arm-pro/x0x-smk37.fwsc"; stager=fixture/stage.py
runner="$d/emu/target/release/fm1-live-strict-peer"
project="$d/fixture/STRESS_POLYWET-$p-$q.objects"
printf '%s  %s\n' "$expected" "$d/$pkg" 4e27cbd65e6b5643f7f25978fa6b8e263f7d037e72cca3465dd5e52205eeaa13 "$runner" "$project_sha" "$project" | sha256sum -c
out="$d/bank-fused-peer-reference-$arm-$p-$q"
mkdir -m700 "$out"; mkdir -m700 "$out/work"; cd "$out"
unset FM1_DNBOX_STAGE_WINDOW FM1_DNBOX_ARP_ONSET_STAGE FM1_DNBOX_909_POLICY FM1_DNBOX_909_INTERVENTION FM1_DNBOX_OP_WINDOW FM1_DNBOX_PEER_BUDGET FM1_DNBOX_XIP_WINDOW FM1_DNBOX_HEAVY_OP FM1_DNBOX_TEST_SHAPER_IDLE FM1_DNBOX_TEST_SHAPER_IDLE_SKIP
export LD_LIBRARY_PATH="$d/alsa/lib" PYTHONPATH="$d/src/tools"
python3 -B "$d/$stager" "$d/$pkg" "$project" "$out" >stage.txt
sha256sum flash.bin >original.sha
export FM1_DNBOX_ABUF=01c484cc FM1_STRICT=1 FM1_NO_SKIP=1 FM1_DNBOX_CALLBACKS=1
export FM1_DNBOX_DMA_TRACE="$out/dma.jsonl" FM1_DUMPRAM="$out/ram" FM1_DNBOX_PCM="$out/pcm.raw"
export FM1_BENCH_KEYS='3550:SEQ PLAY,3600:SEQ PLAY^'
export FM1_USB_SEND="3900:${a}3058;3900:${b}3058;4900:${a}3458;4900:${b}3458;4900:${a}3758;4900:${b}3758;4900:${a}3b58;4900:${b}3b58;4900:${a}3e58;4900:${b}3e58;4900:${a}4158;4900:${b}4158"
printf '%s\n%s\n' "$FM1_BENCH_KEYS" "$FM1_USB_SEND" > tape.txt
"$runner" --fwsc run.fwsc --flash flash.bin --mhz 360 --shot 8500 --usb --lcd-only >run.log 2>&1
sha256sum -c original.sha
grep -q '^dnbox-callback,' run.log
