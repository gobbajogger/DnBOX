#!/bin/bash
set -euo pipefail
d="$(cd "$(dirname "$0")" && pwd)"
model=pro; p=317; q=891; direction=reverse; series=corrected; arm="$1"
for n in "$p" "$q"; do
    [[ "$n" =~ ^[1-9][0-9]{0,2}$ && "$n" -le 906 ]] || exit 2
done
[[ "$p" != "$q" ]] || exit 2
case "$arm" in
 k2) pkg=bank-k2-pro/x0x-smk37.fwsc; expected=17f7cc49885b135d194deb8e5b591e9ca4cae4a0abb5e84edad074f89b6e189f; w=364,14272787440,14306216916;;
 gate) pkg=bank-k2-triangle-gate-pro/x0x-smk37.fwsc; expected=e5628b47d8cd7d8d9b91e677fb9ca5c355479098e026709d80ce2303823bb02d; w=364,14272818614,14306548229;;
 *) exit 2;;
esac
stager=fixture/stage.py
case "$direction" in forward) a=91; b=92;; reverse) a=92; b=91;; *) exit 2;; esac
case "$series" in
legacy)
    runner="$d/emu/target/release/fm1-live-bank"
    runner_sha=a19e3ebe167707cfee8f6073a181ff9813675efa530e8df21d1464043d3b0f55
    prefix="";;
corrected)
    runner="$d/emu/target/release/fm1-live-held-op"
    runner_sha=44369c4d260a30642a279807a57eff078f57b2cc6823a06240c52914167f65dd
    prefix=strict-peer-rebuilt-e367-${arm}-;;
*) exit 2;;
esac
project="$d/fixture/STRESS_POLYWET-$p-$q.objects"
printf '%s  %s\n' "$expected" "$d/$pkg" "$runner_sha" "$runner" | sha256sum -c
out="$d/bank-${prefix}$model-$p-$q"
mkdir -m700 "$out"; mkdir -m700 "$out/work"; cd "$out"
unset FM1_DNBOX_STAGE_WINDOW FM1_DNBOX_ARP_ONSET_STAGE FM1_DNBOX_909_POLICY FM1_DNBOX_909_INTERVENTION FM1_DNBOX_OP_WINDOW FM1_DNBOX_PEER_BUDGET FM1_DNBOX_XIP_WINDOW FM1_DNBOX_HEAVY_OP
export FM1_DNBOX_OP_WINDOW="$w" FM1_DNBOX_STAGE_WINDOW="$w"
export LD_LIBRARY_PATH="$d/alsa/lib" PYTHONPATH="$d/src/tools"
python3 -B "$d/$stager" "$d/$pkg" "$project" "$out" >stage.txt
sha256sum flash.bin >original.sha
export FM1_DNBOX_ABUF=01c484cc FM1_STRICT=1 FM1_NO_SKIP=1 FM1_DNBOX_CALLBACKS=1
export FM1_DNBOX_DMA_TRACE="$out/dma.jsonl" FM1_DUMPRAM="$out/ram" FM1_DNBOX_PCM="$out/pcm.raw"
export FM1_BENCH_KEYS='3550:SEQ PLAY,3600:SEQ PLAY^'
export FM1_USB_SEND="3900:${a}3058;3900:${b}3058;4900:${a}3458;4900:${b}3458;4900:${a}3758;4900:${b}3758;4900:${a}3b58;4900:${b}3b58;4900:${a}3e58;4900:${b}3e58;4900:${a}4158;4900:${b}4158"
printf '%s\n%s\n' "$FM1_BENCH_KEYS" "$FM1_USB_SEND" > tape.txt
"$runner" --fwsc run.fwsc --flash flash.bin --mhz 360 --shot 5500 --usb --lcd-only >run.log 2>&1
sha256sum -c original.sha
grep -q '^dnbox-callback,' run.log
