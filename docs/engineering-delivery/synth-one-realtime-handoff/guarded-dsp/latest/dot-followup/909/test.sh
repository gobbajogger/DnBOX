#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
s=$PWD/base
out=$PWD/host
mkdir -p "$out"
sed -E '/^#define X0X_(DRUM|IMA)_TABLES_DEFINE/d;s@"../x0x_cold.h"@"x0x_cold.h"@;s@"../../hal/fm_mac.h"@"fm_mac.h"@' original.c > "$out/ref.c"
for name in $(grep -oE 'drum909_[a-z_0-9]+\(' "$s/firmware/src/dsp/drum909.h" | sed 's/($//' | sort -u) x0x_dist_names d9_steady_snare_frames d9_steady_tom_frames; do echo "#define $name ref_$name"; done > "$out/rename.h"
sed 's/^int main(void)$/int broad(void)/' "$s/tests/host/drum909_emit_equivalence.c" > "$out/broad.c"
for opt in 0 2; do
 flags=(-O"$opt" -std=c99 -DX0X_HOST -DDNBOX_DIAG_D9_STEADY_SYNTH=1 -DDNBOX_DIAG_D9_TOM_TRIPLE=1 -DDNBOX_DIAG_D9_FULL_MAC=1 -ffp-contract=off -fno-fast-math -fno-builtin -I"$s/firmware/src" -I"$s/firmware/src/dsp" -I"$s/firmware/hal" -I"$s/build/stock909-live-chicago-pro/smk37/gen" -I"$s/build/gen")
 cc "${flags[@]}" -include "$out/rename.h" -c "$out/ref.c" -o "$out/ref.o"
 cc "${flags[@]}" -DDNBOX_DIAG_D9_SWEEP_ONE=1 -DDNBOX_TEST_D9_SWEEP_ONE=1 -c "$s/firmware/src/dsp/drum909.c" -o "$out/test.o"
 cc "${flags[@]}" test.c "$out/broad.c" "$s/firmware/src/dsp/x0x_param.c" "$out/ref.o" "$out/test.o" -lm -o "$out/test"
 "$out/test"
done
