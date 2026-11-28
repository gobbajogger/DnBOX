#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
src=$(realpath "${1:?existing full-cycle synthesis diagnostics tree}")
model=${2:?pro or elite}
case "${3:?batch or tick}" in
 batch) v=batch; macro=DNBOX_S1_COLD_ROOM;;
 tick) v=tick; macro=DNBOX_S1_COLD_ROOM_TICK;;
 *) exit 2;;
esac
cd "$src"
git apply --check "$here/cold-room-$v.patch"
git apply "$here/cold-room-$v.patch"
MODEL="$model" X0X_UI_SMALL_CANVAS=1 X0X_DEV_PADCAL=0 X0X_GEN_CACHE=0 ROOM_TRIAL="$macro" \
python3 -c 'import os; import tools.build as b
b.CFLAGS.extend("-DX0X_CORE_PLAN=3 -DDNBOX_S1_SKIP_FIXED=1 -DDNBOX_S1_LAZY_PEER=1 -DDNBOX_S1_WORK_SPLIT=1 -DDNBOX_S1_SPLIT_START=1 -DS1C_SPLIT_SPAN=112u".split() + ["-D" + os.environ["ROOM_TRIAL"] + "=1"])
b.ORIGINAL_SYNTH_O2_UNITS.update(["s1c","s1u"]); raise SystemExit(b.main())' \
  --board smk37 --nightly-version 0.0.0 --git-sha e00f689dcab38f396dc23325e0f8eef515925489
