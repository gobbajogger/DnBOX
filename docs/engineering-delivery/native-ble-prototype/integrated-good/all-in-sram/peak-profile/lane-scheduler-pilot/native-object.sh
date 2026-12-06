#!/bin/bash
set -euo pipefail
s=$(realpath "${1:?source tree}")
d=$(realpath "${2:?output directory}")
tc=$(realpath "${JIELI_INCLUDE:?JieLi include directory}")
cd "$s"
read -r -a flags <<<"$(tr '\n' ' ' <"${DNBOX_SINE_FLAGS:?full sine flags}")"
for v in 0 1; do
 "${PI32_LLVM_BIN:?PI32 LLVM bin}/clang" --target=pi32v2-none-elf -mcpu=r3 -O2 -ffp-contract=off -fno-builtin -ffunction-sections -fdata-sections -Wall -Wno-unused-function -DBOARD_SMK37=1 -DX0X_USB_37PRO=1 -DX0X_CORE_PLAN=3 -DX0X_S1C=1 -DX0X_ORIGINAL_SYNTH=1 -DX0X_SYNTHONE_PATCH=1 -DDNBOX_DIAG_NATIVE_BLE=1 "${flags[@]}" -DDNBOX_DIAG_MEASURED_JOB_MIX=$v -Ifirmware/hal -Ifirmware/src -Ifirmware/src/dsp -Ibuild/gen -Iexperiments/original_synth -Iexperiments/wobble -idirafter "$tc" -c firmware/src/app/engine.c -o "$d/engine-$v.o" >"$d/engine-$v.log" 2>&1 || { tail -30 "$d/engine-$v.log";exit 1; }
 "$PI32_LLVM_BIN/llvm-size" "$d/engine-$v.o"
done
