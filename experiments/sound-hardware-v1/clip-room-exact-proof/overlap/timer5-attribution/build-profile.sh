#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
src=$(realpath "${1:?prepared neutral full sine table tree}")
m=${2:?1 for whole C handler, 2 for scan/watch split}
[[ $m == 1 || $m == 2 ]]
cd "$src"
if git apply --check "$here/timer-measure.patch";then
  git apply "$here/timer-measure.patch"
else
  git apply --reverse --check "$here/timer-measure.patch"
fi
MODEL=pro X0X_UI_SMALL_CANVAS=1 X0X_DEV_PADCAL=0 X0X_GEN_CACHE=0 TMR=$m \
python3 -c 'import os; import tools.build as b
b.CFLAGS.extend("-DX0X_CORE_PLAN=3 -DDNBOX_S1_SKIP_FIXED=1 -DDNBOX_S1_LAZY_PEER=1 -DDNBOX_S1_WORK_SPLIT=1 -DDNBOX_S1_SPLIT_START=1 -DS1C_SPLIT_SPAN=112u".split()+["-DDNBOX_TMR_PROFILE="+os.environ["TMR"]])
b.ORIGINAL_SYNTH_O2_UNITS.update(["s1c","s1u"]); raise SystemExit(b.main())' \
--board smk37 --nightly-version 0.0.0 --git-sha e00f689dcab38f396dc23325e0f8eef515925489
