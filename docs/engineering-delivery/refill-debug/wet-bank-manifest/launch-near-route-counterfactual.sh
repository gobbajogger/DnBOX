#!/bin/bash
set -euo pipefail
d="$(cd "$(dirname "$0")" && pwd)"
arm="$1"; model=pro; p="$2"; q="$3"
case "$arm" in
 native) intervention=0;;
 reroute) intervention=1;;
 *) exit 2;;
esac
case "$p-$q" in
 17-346) a=91; b=92; w=365,14318455912,14355332022; fixture_sha=319ea9e711bd6e5b4c63b84f818891c0084ab095f407f98e2cc8f138e97984d2; tape_sha=11e5292ab62abb94c32abb011ab583b1d16c1f6f7655312823ab11b50788d93e;;
 346-17) a=92; b=91; w=364,14251602012,14288169922; fixture_sha=47b8ca436c6a2c2f2ef808451fe02227d4dadaf0146f66e590345353d594e644; tape_sha=db77bbdb626d4863fa20145abfce68232cbb16df1bbe3d9345d05897d51f281d;;
 *) exit 2;;
esac
pkg=stock-pro/x0x-smk37.fwsc
expected=9ef4baa18538eaf496dc64e21c7263c4fd6a2130df2b87890dc02a0e0b99e956
stager=fixture/stage.py
runner="$d/emu/target/release/fm1-live-near-route"
runner_sha="$(cut -d' ' -f1 "$d/near-route-runner.sha")"
prefix=near-route-$arm-
project="$d/fixture/STRESS_POLYWET-$p-$q.objects"
printf '%s  %s\n' "$expected" "$d/$pkg" "$runner_sha" "$runner" | sha256sum -c
printf '%s  %s\n' "$fixture_sha" "$project" | sha256sum -c
out="$d/bank-${prefix}$model-$p-$q"
mkdir -m700 "$out"; mkdir -m700 "$out/work"; cd "$out"
unset FM1_DNBOX_STAGE_WINDOW FM1_DNBOX_ARP_ONSET_STAGE FM1_DNBOX_909_HYSTERESIS FM1_DNBOX_909_ONSET_SWAP FM1_DNBOX_909_ONSET_WINDOW FM1_DNBOX_909_TRACE_COST FM1_DNBOX_OP_WINDOW FM1_DNBOX_PEER_BUDGET FM1_DNBOX_XIP_WINDOW FM1_DNBOX_HEAVY_OP
unset FM1_DNBOX_PAIR4_SECOND_SPAN FM1_DNBOX_NEAR_ROUTE
if [[ "$intervention" == 1 ]]; then export FM1_DNBOX_NEAR_ROUTE="$p-$q"; fi
export FM1_DNBOX_STAGE_WINDOW="$w"
export LD_LIBRARY_PATH="$d/alsa/lib" PYTHONPATH="$d/src/tools"
python3 -B "$d/$stager" "$d/$pkg" "$project" "$out" >stage.txt
sha256sum flash.bin >original.sha
export FM1_DNBOX_ABUF=01c484cc FM1_STRICT=1 FM1_NO_SKIP=1 FM1_DNBOX_CALLBACKS=1
export FM1_DNBOX_DMA_TRACE="$out/dma.jsonl" FM1_DUMPRAM="$out/ram" FM1_DNBOX_PCM="$out/pcm.raw"
export FM1_BENCH_KEYS='3550:SEQ PLAY,3600:SEQ PLAY^'
export FM1_USB_SEND="3900:${a}3058;3900:${b}3058;4900:${a}3458;4900:${b}3458;4900:${a}3758;4900:${b}3758;4900:${a}3b58;4900:${b}3b58;4900:${a}3e58;4900:${b}3e58;4900:${a}4158;4900:${b}4158"
printf '%s\n%s\n' "$FM1_BENCH_KEYS" "$FM1_USB_SEND" > tape.txt
printf '%s  %s\n' "$tape_sha" tape.txt | sha256sum -c
"$runner" --fwsc run.fwsc --flash flash.bin --mhz 360 --shot 5500 --usb --lcd-only >run.log 2>&1
sha256sum -c original.sha
grep -q '^dnbox-callback,' run.log
[[ "$(grep -c '^dnbox-near-intervention,' run.log || true)" == "$intervention" ]]
