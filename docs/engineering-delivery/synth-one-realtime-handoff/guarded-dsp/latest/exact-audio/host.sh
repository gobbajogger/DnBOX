#!/bin/bash
set -eu
cd /workspace/scratch/dnbox-20261129-exact-audio
src=$PWD/tree/firmware/src
flags=(-I/workspace/scratch/dnbox-heavy-guarded-arp-compose/build/smk37-elite/gen -O2 -g -ffp-contract=off -I"$src" -I"$src/dsp" -fsanitize=address,undefined -fno-sanitize-recover=all)
re=()
for n in x0x_fx_beats fxbus_nparams fxbus_param fxbus_param_si fxbus_get fxbus_init fxbus_set fxbus_set_bpm fxbus_process fxbus_process_st; do re+=("-D$n=ref_$n"); done
cc "${flags[@]}" "${re[@]}" -c "$src/dsp/fxbus.c" -o ref.o
cc "${flags[@]}" -DDNBOX_DIAG_LINEAR_VERB=1 compare-host.c "$src/dsp/x0x_param.c" ref.o -lm -o host
./host > host.log
