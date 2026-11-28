#!/usr/bin/env bash
# Use already composed pinned fixture directories (bench.fwsc and flash.bin).
set -euo pipefail
bin=$(realpath "${1:?emulator}"); input=$(realpath "${2:?replay inputs}")
elf=$(realpath "${3:?matching ELF}"); out=${4:?new output path}
mode=${5:?control or witness}; scene=${6:?solo or kits}; mhz=${7:-360}
mkdir "$out"; cd "$out"
cp "$input"/{bench.fwsc,flash.bin} ./
sha256sum "$bin" "$elf" bench.fwsc flash.bin > inputs.sha256
extra=()
case "$scene" in solo);; kits) extra+=('FM1_BENCH_KEYS=3550:SEQPLAY,3600:SEQPLAY^');; *) exit 2;; esac
case "$mode" in control);; witness)
    base=$(readelf -sW "$elf" | awk '$8=="abuf" && $3==8192{print $2}')
    [[ "$base" =~ ^[0-9a-fA-F]{8}$ ]]
    extra+=("FM1_DNBOX_DMA_BASE=$base")
    ;; *) exit 2;; esac
env -i PATH="$PATH" HOME="$PWD" TMPDIR="$PWD" FM1_STRICT=1 FM1_NO_SKIP=1 FM1_DUMPRAM=ram.bin FM1_AUDIO_TRACE=1 \
    FM1_USB_SEND='4400:923058;4403:923458;4406:923758;4409:923b58;4412:923e58;4415:924358' "${extra[@]}" \
    "$bin" --fwsc bench.fwsc --mhz "$mhz" --usb --lcd-only --shot 5300 --record - --flash flash.bin >/dev/null 2>run.log
