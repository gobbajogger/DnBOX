#!/usr/bin/env bash
# New SRAM-baseline runs only. Do not use historical flash screen wrappers.
set -euo pipefail
tool_dir=$(cd "$(dirname "$0")" && pwd)
e=$(realpath "${1:?built ELF}")
nm=$(realpath "${2:?vendor nm}")
dis=$(realpath "${3:?vendor objdump}")
decoder=$(realpath "${4:?strict public emulator disassembler}")
emu=$(realpath "${5:?pinned fm1-live}")
run=$(realpath "${6:?staged run directory}")
shot=${7:?guest duration in milliseconds}
lo=${8:?execution witness start tick}
hi=${9:?execution witness stop tick}
if [[ -n "${FM1_DNBOX_ROUTE_SELECTOR:-}" || -n "${FM1_TPROF:-}" ]]; then
  echo "SRAM baseline requires normal route, with no timing override" >&2; exit 2
fi
cd "$run"
test -s run.fwsc && test -s flash.bin
for f in run.log sram-admission.json dma.jsonl pcm.raw ram sram-static.log; do test ! -e "$f"; done
python3 "$tool_dir/audit_sram_calls.py" "$e" "$nm" "$dis" "$decoder" >sram-static.log || {
  cat sram-static.log >&2; exit 2;
}
"$nm" -nS "$e" >symbols
printf '%s\n' "${FM1_BENCH_KEYS:?pin the exact transport tape}" > transport.tape
printf '%s\n' "${FM1_USB_SEND:?pin the exact MIDI tape}" > midi.tape
printf 'shot_ms=%s\nstart_tick=%s\nstop_tick=%s\n' "$shot" "$lo" "$hi" > witness.window
sha256sum "$e" "$emu" run.fwsc flash.bin transport.tape midi.tape witness.window >inputs.sha
python3 "$tool_dir/strict_sram_gate.py" . --map "$lo" "$hi" >sram.map
export FM1_DNBOX_ABUF="$(awk '$NF=="abuf" {print $1;exit}' symbols)"
test -n "$FM1_DNBOX_ABUF"
export FM1_STRICT=1 FM1_NO_SKIP=1 FM1_RESET_TRACE=1 DNBOX_TIMING_MAP="$run/sram.map"
export FM1_DNBOX_DMA_TRACE="$run/dma.jsonl" FM1_DNBOX_PCM="$run/pcm.raw" FM1_DUMPRAM="$run/ram"
mkdir -p work
"$emu" --fwsc run.fwsc --flash flash.bin --mhz 360 --shot "$shot" --usb --lcd-only >run.log 2>&1
sha256sum -c inputs.sha
python3 "$tool_dir/strict_sram_gate.py" . >sram-admission.tmp
mv sram-admission.tmp sram-admission.json
