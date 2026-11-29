#!/usr/bin/env bash
set -euo pipefail
W=/workspace/scratch/3a7051e761a0; T=/tmp/dn-real; S=$(realpath "$1"); O=$(realpath -m "$2"); D=$T/d/overlap/zero-dropout-matrix/full-518
m=${MODEL:-pro}; tag=''; [[ $m == pro ]] || tag=-elite
mkdir -p "$O"
export RECEIPT="$O" JIELI_TOOLCHAIN="$W/prereqs/toolchain" AC79_SDK="$W/prereqs/sdk" PYTHONPATH="$S" MODEL="$m" X0X_UI_SMALL_CANVAS=1 X0X_DEV_PADCAL=0 X0X_GEN_CACHE=0
cd "$S"
python3 "$D/stock-codegen-rng/build-instrumented.py" >"$O/build.log" 2>&1
cp "build/x0x-smk37$tag.fwsc" "$O/pro.fwsc"; cp "build/smk37$tag/x0x.elf" "$O/pro.elf"
ln -sfn "smk37$tag/gen" "$S/build/gen"
bash "$D/build-codex-project.sh" "$S" "$S/build/smk37$tag/fdata.img" "$O/project.objects"
j=$JIELI_TOOLCHAIN/pi32v2
"$j/bin/clang" -target pi32v2 -isystem "$j/include" -I "$S/firmware/src" -I "$S/firmware/src/dsp" -I "$S/experiments/original_synth" -DX0X_ORIGINAL_SYNTH=1 -DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1 -DDNBOX_S1_PHASE_ABI=1 -S "$D/layout.c" -o "$O/layout.s"
bash "$T/d/seed.sh" "$S" "$m" "$O/pro.fwsc" "$O/seed.bin"
ctl=$W/out/controller.img
[[ $m == pro ]] || ctl=${ELITE_CONTROLLER:?}
bash "$D/stage-replay.sh" "$S" "$O/pro.fwsc" "$ctl" "$O/seed.bin" "$O/project.objects" "$W/restored-gate/fm1-live-ba83317a" "$O/run"
python3 "$D/full-receipt.py" "$O/pro.elf" "$O/layout.s" "$O/run" > "$O/receipt.json"
