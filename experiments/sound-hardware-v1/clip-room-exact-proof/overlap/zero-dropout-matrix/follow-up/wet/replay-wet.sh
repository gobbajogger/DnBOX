#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
h=$(realpath "${1:?directory holding pinned replay-kits.sh and receipt.py}")
src=$(realpath "${2:?source checkout matching your ELF}")
package=$(realpath "${3:?stock model package}")
elf=$(realpath "${4:?matching ELF}")
ctl=$(realpath "${5:?stock model controller companion}")
seed=$(realpath "${6:?model-matched clean seed}")
out=$(realpath -m "${7:?new output directory}")
jieli=$(realpath "${JIELI_TOOLCHAIN:?directory holding pi32v2}")
mkdir "$out"
bash "$d/build-wet-project.sh" "$src" "$out/wet.bin" > "$out/generate.log"
(
    cd "$src"
    "$jieli/pi32v2/bin/clang" -target pi32v2 -isystem "$jieli/pi32v2/include" \
      -I firmware/src -I firmware/src/dsp -I experiments/original_synth \
      -DX0X_ORIGINAL_SYNTH=1 -DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1 \
      -S "$d/layout.c" -o "$out/layout.s"
)
MIDI='4400:923058;4403:923458;4406:923758;4409:923b58;4412:923e58;4415:924358' \
    PROJECT="$out/wet.bin" SEED="$seed" \
    bash "$h/replay-kits.sh" "$src" "$package" "$ctl" "$out/run" "$elf"
python3 "$h/receipt.py" "$elf" "$out/run" 1 >"$out/strict-receipt.json"
python3 "$d/check-native.py" "$elf" "$out/run/ram.bin" "$out/layout.s" | tee "$out/wet-witness.json"
