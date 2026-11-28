#!/bin/bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
cd "${1:?full-sine composition source}"
macro=0
case "${2:?slope, pair, or align}" in
slope|pair)
    git apply --check "$d/diode-table.patch"; git apply "$d/diode-table.patch"
    cp "$d/d9_diode_lerp_table.h" firmware/src/dsp
    if [[ $2 == slope ]]; then macro=1; else macro=2; fi;;
align) git apply --check "$d/align-table-unit.patch"; git apply "$d/align-table-unit.patch"; export DNBOX_ALIGN_909=1;;
*) exit 2;;
esac
DIODE=$macro MODEL=pro X0X_UI_SMALL_CANVAS=1 X0X_DEV_PADCAL=0 X0X_GEN_CACHE=0 \
python3 -c 'import os; import tools.build as b
b.CFLAGS.extend("-DX0X_CORE_PLAN=3 -DDNBOX_S1_SKIP_FIXED=1 -DDNBOX_S1_LAZY_PEER=1 -DDNBOX_S1_WORK_SPLIT=1 -DDNBOX_S1_SPLIT_START=1 -DS1C_SPLIT_SPAN=112u".split()+["-DDNBOX_D9_DIODE_TABLE="+os.environ["DIODE"]])
b.ORIGINAL_SYNTH_O2_UNITS.update(["s1c","s1u"]); raise SystemExit(b.main())' \
--board smk37 --nightly-version 0.0.0 --git-sha e00f689dcab38f396dc23325e0f8eef515925489
