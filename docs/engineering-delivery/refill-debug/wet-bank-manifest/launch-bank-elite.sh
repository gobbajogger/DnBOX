#!/bin/bash
set -euo pipefail
d="$(cd "$(dirname "$0")" && pwd)"
p=$1 q=$2
case "$p/$q" in
303/649|649/303|863/637|637/863|270/627|627/270) ;;
*) echo "Not in validated first three manifest pairs"; exit 2;;
esac
runner="$d/emu/target/release/fm1-live-bank"
bin="$d/stock-elite/x0x-smk37-elite.fwsc"
project="$d/fixture/STRESS_POLYWET-$p-$q.objects"
printf '%s  %s\n' 3afacd56d6469ec7ae0675c55e64c522a571a7b173c153b49e8c4cd4734e9b00 "$bin" | sha256sum -c
out="$d/bank-elite-$p-$q"
mkdir -m700 "$out"; mkdir -m700 "$out/work"; cd "$out"
unset FM1_DNBOX_STAGE_WINDOW FM1_DNBOX_ARP_ONSET_STAGE FM1_DNBOX_909_POLICY FM1_DNBOX_909_INTERVENTION FM1_DNBOX_OP_WINDOW
export LD_LIBRARY_PATH="$d/alsa/lib" PYTHONPATH="$d/src/tools"
python3 -B "$d/fixture/stage-elite.py" "$bin" "$project" "$out" >stage.txt
sha256sum flash.bin >original.sha
export FM1_DNBOX_ABUF=01c484cc FM1_STRICT=1 FM1_NO_SKIP=1 FM1_DNBOX_CALLBACKS=1
export FM1_DNBOX_DMA_TRACE="$out/dma.jsonl" FM1_DUMPRAM="$out/ram" FM1_DNBOX_PCM="$out/pcm.raw"
export FM1_BENCH_KEYS='3550:SEQ PLAY,3600:SEQ PLAY^'
a=91; b=92
case "$p/$q" in 649/303|637/863|627/270) a=92; b=91;; esac
export FM1_USB_SEND="3900:${a}3058;3900:${b}3058;4900:${a}3458;4900:${b}3458;4900:${a}3758;4900:${b}3758;4900:${a}3b58;4900:${b}3b58;4900:${a}3e58;4900:${b}3e58;4900:${a}4158;4900:${b}4158"
printf '%s\n%s\n' "$FM1_BENCH_KEYS" "$FM1_USB_SEND" > tape.txt
"$runner" --fwsc run.fwsc --flash flash.bin --mhz 360 --shot 8500 --usb --lcd-only >run.log 2>&1
sha256sum -c original.sha
grep -q '^dnbox-callback,' run.log
