#!/bin/bash
set -euo pipefail
d="$(cd "$(dirname "$0")" && pwd)"
mode=$1 lane=$2
case "$mode" in
  baseline|red|unobserved) runner="$d/baseline-bin/fm1-live" ;;
  observed) runner="$d/emu/target/release/fm1-live" ;;
  *) exit 2 ;;
esac
case "$lane" in 2|900);; *) exit 2;; esac
o="$d/predictor-runs/$mode-$lane"
b="$d/src/build/lane-stock-boundary-elite/x0x-smk37-elite.fwsc"
case "$lane" in
  2) project_sha=5ad31551b44172ffaa8a21132eb2918a61b375a812fdc078c422e9a97bc88111 ;;
  900) project_sha=5e906c00f398a7a1127dfbdf6c7d369e65b5c8563284ce7a088e3851e661dc13 ;;
esac
printf '%s  %s\n' 3afacd56d6469ec7ae0675c55e64c522a571a7b173c153b49e8c4cd4734e9b00 "$b" "$project_sha" "$d/fixture/factory-$lane.objects" | sha256sum --status -c
mkdir -pm700 "$o" "$o/work"
export LD_LIBRARY_PATH="$d/alsa/lib" PYTHONPATH="$d/src/tools"
python3 -B "$d/fixture/stage-elite.py" "$b" "$d/fixture/factory-$lane.objects" "$o" > "$o/stage.txt"
cd "$o"; sha256sum flash.bin > original.sha
export FM1_DNBOX_ABUF=01c484cc FM1_STRICT=1 FM1_NO_SKIP=1 FM1_DNBOX_DMA_TRACE="$PWD/dma.jsonl" FM1_DUMPRAM="$PWD/ram" FM1_DNBOX_PCM="$PWD/pcm.raw"
export FM1_BENCH_KEYS='3550:SEQ PLAY,3600:SEQ PLAY^'
a=91; b=92; if [[ "$lane" == 900 ]]; then a=92; b=91; fi
export FM1_USB_SEND="4400:${a}3058;4400:${b}3058;4403:${a}3458;4403:${b}3458;4406:${a}3758;4406:${b}3758;4409:${a}3b58;4409:${b}3b58;4412:${a}3e58;4412:${b}3e58;4415:${a}4158;4415:${b}4158"
if [[ "$mode" == observed || "$mode" == red ]]; then export FM1_DNBOX_CALLBACKS=1; fi
printf '%s\n%s\n' "$FM1_BENCH_KEYS" "$FM1_USB_SEND" > tape.txt
"$runner" --fwsc run.fwsc --flash flash.bin --mhz 360 --shot 6500 --usb --lcd-only >run.log 2>&1
sha256sum -c original.sha
if [[ "$mode" == observed || "$mode" == red ]]; then grep -q '^dnbox-callback,' run.log || { echo "no callback observations"; exit 19; }; fi
