#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
s="$d/src"; p="$d/proof"; o="$d/out"; tag=$1; scena=$2
WS=/workspace/scratch/3a7051e761a0
export JIELI_TOOLCHAIN=$WS/prereqs/toolchain AC79_SDK=$WS/prereqs/sdk SDK_LOCAL=$WS/prereqs/sdk EMULATOR=$WS/restored-gate/fm1-live-ba83317a
project="$o/$scena.bin"; pkg="$o/$tag-pro.fwsc"; elf="$o/$tag-pro.elf"
if [[ ! -s "$project" ]]; then
  if [[ "$scena" == wet ]]; then
    bash "$p/overlap/zero-dropout-matrix/follow-up/wet/build-wet-project.sh" "$s" "$project"
  else
    SYNTH_OWNER=B SYNTH_KIT=2 bash "$p/build-project.sh" "$s" "$project"
  fi
fi
if [[ ! -s "$o/seed.bin" ]]; then bash "$p/seed.sh" "$s" pro "$pkg" "$o/seed.bin"; fi
export PROJECT="$project" SEED="$o/seed.bin" MIDI='4400:923058;4403:923458;4406:923758;4409:923b58;4412:923e58;4415:924358'
bash "$p/replay-kits.sh" "$s" "$pkg" "$WS/out/controller.img" "$o/$tag-$scena" "$elf"
python3 "$p/receipt.py" "$elf" "$o/$tag-$scena" 1 > "$o/$tag-$scena/receipt.json"
