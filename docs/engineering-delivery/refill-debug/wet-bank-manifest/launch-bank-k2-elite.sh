#!/bin/bash
set -euo pipefail
d="$(cd "$(dirname "$0")" && pwd)"
model="$1"; p="$2"; q="$3"; direction="$4"; series="${5:-legacy}"
for n in "$p" "$q"; do
    [[ "$n" =~ ^[1-9][0-9]{0,2}$ && "$n" -le 906 ]] || exit 2
done
[[ "$p" != "$q" ]] || exit 2
case "$model" in
pro)
    pkg=bank-k2-pro/x0x-smk37.fwsc; stager=fixture/stage.py
    expected=17f7cc49885b135d194deb8e5b591e9ca4cae4a0abb5e84edad074f89b6e189f;;
elite)
    pkg=bank-k2-elite/x0x-smk37-elite.fwsc; stager=fixture/stage-elite.py
    expected=e7c17c034210a8a387a225bf7f5260ea0aab4a07d375f0972cdfc906ce46f51b;;
*) exit 2;;
esac
case "$direction" in forward) a=91; b=92;; reverse) a=92; b=91;; *) exit 2;; esac
case "$series" in
legacy)
    runner="$d/emu/target/release/fm1-live-bank"
    runner_sha=a19e3ebe167707cfee8f6073a181ff9813675efa530e8df21d1464043d3b0f55
    prefix="";;
corrected)
    runner="$d/emu/target/release/fm1-live-strict-peer-rebuilt"
    runner_sha=673ae8f6264f9d69b9b60994ed51a9a55cb48640b722b1e0e01798d9ce079f7e
    prefix=strict-peer-rebuilt-k2-;;
*) exit 2;;
esac
project="$d/fixture/STRESS_POLYWET-$p-$q.objects"
printf '%s  %s\n' "$expected" "$d/$pkg" "$runner_sha" "$runner" | sha256sum -c
out="$d/bank-${prefix}$model-$p-$q"
mkdir -m700 "$out"; mkdir -m700 "$out/work"; cd "$out"
unset FM1_DNBOX_STAGE_WINDOW FM1_DNBOX_ARP_ONSET_STAGE FM1_DNBOX_909_POLICY FM1_DNBOX_909_INTERVENTION FM1_DNBOX_OP_WINDOW FM1_DNBOX_PEER_BUDGET FM1_DNBOX_XIP_WINDOW FM1_DNBOX_HEAVY_OP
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
