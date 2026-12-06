set -euo pipefail
R=$(cd "$(dirname "$0")/.." && pwd)
d=$R/costscan
out=$d
name=$1
label=${DNBOX_SCAN_LABEL:-$name}
shift
cd "$R/$name"
 cc -std=c11 -D_POSIX_C_SOURCE=200809L -O2 -fno-fast-math -ffp-contract=off -ffunction-sections -fdata-sections \
   -DX0X_HOST=1 -DX0X_S1C=1 -DDNBOX_S1_SKIP_FIXED=1 -DDNBOX_S1_SILENT_ADVANCE=1 \
   -DDNBOX_DIAG_STEADY_VOICE=1 -DDNBOX_DIAG_LOWCUT_KERNEL=1 -DDNBOX_DIAG_PREPARED_MAC=1 \
   -DDNBOX_DIAG_PREPARED_LEAVES=1 -DDNBOX_DIAG_FMAC=1 -DDNBOX_DIAG_S1_INLINE_DISPATCH=1 \
   -DDNBOX_DIAG_S1_STEADY_EDGE=1 -DDNBOX_S1_WORK_SPLIT=1 -DDNBOX_S1_PREFILL_LOWER=1 -DDNBOX_S1_COMMIT_TILE=1 \
   -DDNBOX_DIAG_S1_ROOM_SPAN=1 -DDNBOX_DIAG_S1_FIXED_WET_COEFFS=1 -DDNBOX_DIAG_S1_ROOM_INLINE_HP=1 -DDNBOX_DIAG_S1_EDGEFREE=1 -DDNBOX_DIAG_S1_BLEP_KIND0=1 -DDNBOX_DIAG_S1_INTEDGE=1 -DDNBOX_DIAG_S1_DROP_FP_EDGEFREE=1 -DDNBOX_DIAG_S1_PHASER_UNROLL4=1 -DDNBOX_DIAG_S1_PHASER_GUARD_TILE=1 \
   "$@" -Ifirmware/src -include firmware/src/dsp/s1c/s1c_config.h "$d/scan.c" \
   firmware/src/app/s1c_part.c firmware/src/dsp/s1pack/s1pack.c firmware/src/dsp/s1c/s1c_front.c firmware/src/dsp/s1c/s1u.c \
   -Wl,--gc-sections -lm -o "$out/$label"
"$out/$label" "$R/s1-906.pack" >"$out/$label.csv"
