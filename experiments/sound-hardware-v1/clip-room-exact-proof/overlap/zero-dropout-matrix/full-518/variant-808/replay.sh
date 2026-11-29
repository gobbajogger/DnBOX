#!/usr/bin/env bash
set -euo pipefail
r=$(realpath "${1:?scratch root}"); v=${2:?variant}
p="$r/proof"; s="$r/fw"; n="$r/native"
w="$p/overlap/zero-dropout-matrix/follow-up/wet"
gate="$p/overlap/zero-dropout-matrix/throughput-search/gate"
test -f "$n/$v-pro.elf"
o="$n/run-$v"
MIDI='4400:923058;4403:923458;4406:923758;4409:923b58;4412:923e58;4415:924358' PROJECT="$n/wet.bin" SEED="$n/pro.seed" bash "$p/replay-kits.sh" "$s" "$n/$v-pro.fwsc" "$n/pro.ctl" "$o" "$n/$v-pro.elf"
python3 "$p/receipt.py" "$n/$v-pro.elf" "$o" 1 > "$o/receipt.json"
python3 "$w/check-native.py" "$n/$v-pro.elf" "$o/ram.bin" "$w/layout.s" > "$o/wet.json"
python3 "$gate/check.py" "$n/$v-pro.elf" "$o" > "$o/drum.json"
