#!/bin/bash
set -eu
ulimit -c 0
cd "$(dirname "$0")"
export TMPDIR="$PWD"
trap 'rm -f current.c base.o candidate.o check' EXIT
root="${FIRMWARE_ROOT:?set FIRMWARE_ROOT to the checkout}/firmware"
src=$root/src/dsp
flags=(-O2 -pipe -std=gnu11 -DX0X_HOST=1 -DDNBOX_DIAG_LINEAR_VERB="${LINEAR:-0}" -ffp-contract=off -fno-fast-math -ffunction-sections -fdata-sections -I"$src" -I"$root/../build/nightly-direct-pro/smk37/gen")
defs=(); for s in fxbus_nparams fxbus_param fxbus_param_si fxbus_get fxbus_set fxbus_set_bpm fxbus_init fxbus_process fxbus_process_st x0x_fx_beats; do defs+=("-D$s=stock_$s"); done
cc "${flags[@]}" "${defs[@]}" -c "$src/fxbus.c" -o base.o
if [ "${RED:-0}" = 1 ]; then sed 's/__builtin_memcpy(out_l, dry_l, (unsigned)n \* sizeof(float));/__builtin_memset(out_l, 0, (unsigned)n * sizeof(float));/' "${1:-$src/fxbus.c}" > current.c; else cp "${1:-$src/fxbus.c}" current.c; fi
cc "${flags[@]}" -DDNBOX_DIAG_FX_REV_DRY_COPY=1 -c current.c -o candidate.o
cc "${flags[@]}" wet-copy-host-test.c "$src/drum909.c" base.o candidate.o -Wl,--gc-sections -lm -o check
./check
