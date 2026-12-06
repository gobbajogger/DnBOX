#!/bin/bash
# Only run with parent approval; this script builds local diagnostics, never
# publishes, merges, flashes a device or writes to any source checkout.
set -euo pipefail
O=$(cd "$(dirname "$0")" && pwd)
R=/tmp/dnperf
BASE=$R/packed-room-frame-noise
CFG=chicagofixed64diag
TRIAL=$R/$CFG
D=$BASE/docs/engineering-delivery/synth-one-realtime-handoff/guarded-dsp
FLAGS=$R/packed-room-frame-noise-owner/flags.txt
SETTINGS=$D/realtime-playback/direct-settings.json
export PYTHONDONTWRITEBYTECODE=1
mode=${1:-plan}
model=${2:-pro}
case "$model" in pro) tag=smk37;; elite) tag=smk37-elite;; *) exit 2;; esac

if [[ "$mode" == plan ]]; then
  echo "Unexecuted plan: fresh $TRIAL, $model sequentially; use $FLAGS and $SETTINGS."
  echo "DNBOX_DIAG_CHICAGO_TABLE_FIXED64=1 python3 -B $D/build-diagnostic.py $model --profile nightly-direct-$model --flags $FLAGS --settings $SETTINGS --nightly-version 0.0.31"
  echo "Matched controls: p627-wet-chi and p827-chi, phase 0 / 8500 ms / strict 360 MHz."
  exit
fi
[[ "$mode" == build && "${DNBOX_CHICAGO_NATIVE_APPROVED:-0}" == 1 ]] || { echo "Not approved: native trial not run" >&2; exit 2; }
avail=$(df -Pk "$R" | awk 'NR==2{print $4}')
(( avail >= 30*1024 )) || { echo "Need >=30 MiB free on $R before native trial" >&2; exit 2; }
source "$R/env"
D=$BASE/docs/engineering-delivery/synth-one-realtime-handoff/guarded-dsp
echo "430d2d6d12f91b12a6b88e901550d5854b1c6cf5d9aff72ab9b0fbf68cdbbbeb  $FLAGS" | sha256sum -c -
echo "f1751d7d654b7de4a36a4050d85c5379ea0b83615799b8d801a773a1f0a61060  $SETTINGS" | sha256sum -c -
[[ "$(cat "$R/src/.git/worktrees/attacksub/HEAD")" == d49d780c24c5f74bcf10a4ff6120127f994a7224 ]]
if [[ ! -e "$TRIAL" ]]; then
  mkdir -p "$TRIAL/tools"
  for path in "$BASE"/* "$BASE"/.git; do
    name=${path##*/}
    case "$name" in build|tools|experiments|firmware) continue;; esac
    ln -s "$path" "$TRIAL/"
  done
  for path in "$BASE"/tools/*; do
    name=${path##*/}
    case "$name" in build.py|gen_chicago_fast32.py|__pycache__) continue;; esac
    ln -s "$path" "$TRIAL/tools/"
  done
  # Native tool args are resolved relative to SRC; shared symlink targets
  # escape that check. Link immutable source files, then break the one edited link.
  cp -al "$BASE/firmware" "$BASE/experiments" "$TRIAL/"
  rm "$TRIAL/experiments/original_synth/chicago_packed.c"
  for path in tools/build.py tools/gen_chicago_fast32.py experiments/original_synth/chicago_packed.c; do
    cp "$BASE/$path" "$TRIAL/$path"
  done
  patch -p1 -d "$TRIAL" < "$O/native-fixed64.patch"
  touch "$TRIAL/.chicago-fixed64-owner"
fi
[[ -f "$TRIAL/.chicago-fixed64-owner" && ! -L "$TRIAL/build" ]]
cd "$TRIAL"
# Never write the shared generation cache. The toolchain / SDK are read-only.
export X0X_GEN_CACHE=0 JIELI_DOCKER=0 X0X_S1C=1 X0X_SYNTHONE_PATCH=1
export X0X_FITTAB_IN_APP=1 X0X_FITTAB_RODATA=1 X0X_DEV_PADCAL=0
variant=${DNBOX_CHICAGO_NATIVE_VARIANT:-1}
[[ "$variant" == 0 || "$variant" == 1 ]]
export DNBOX_DIAG_CHICAGO_TABLE_FIXED64=$variant
python3 -B "$D/build-diagnostic.py" "$model" --profile "nightly-direct-$model" \
    --flags "$FLAGS" --settings "$SETTINGS" --nightly-version 0.0.31 \
    |& tee "$TRIAL/build-$model-v$variant.log"
elf="$TRIAL/build/nightly-direct-$model/$tag/x0x.elf"
objdump="$JIELI_TOOLCHAIN/common/bin/objdump"
ref="$O/fixed"
if [[ "$variant" == 0 ]]; then ref="$BASE/build/nightly-direct-$model/$tag/gen"; fi
cmp "$TRIAL/build/nightly-direct-$model/$tag/gen/p_a.h" "$ref/p_a.h"
cmp "$TRIAL/build/nightly-direct-$model/$tag/gen/p_e.h" "$ref/p_e.h"
cmp "$TRIAL/build/nightly-direct-$model/$tag/app.ld" "$BASE/build/nightly-direct-$model/$tag/app.ld"
python3 -B "$R/inlinepair-proof/audit-inline.py" "$elf" "$objdump" \
    "$R/emu/target/release/fm1-emu" --nightly-direct | tee "$TRIAL/layout-$model-v$variant.txt"
"$DNBOX_NM" -nS "$elf" | awk '$NF ~ /^(p_a|p_e|chicago_fast32_lookup|_s1_hot_load_end|_delay_lease_load_end|_delay_ring_start|_delay_ring_end|_pool_end|_etext)$/'
sha256sum "$elf"
