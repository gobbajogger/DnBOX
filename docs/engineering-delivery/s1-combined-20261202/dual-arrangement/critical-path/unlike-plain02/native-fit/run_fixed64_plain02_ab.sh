#!/bin/bash
set -euo pipefail
O=$(cd "$(dirname "$0")" && pwd)
R=/tmp/dnperf
B="$O/p867-fixed64-ab"
K=p867-900-directpair
[[ ! -e "$B" ]] || { echo "Use a fresh output directory, do not overwrite receipts"; exit 2; }
mkdir -p "$B"/{donor,candidate,src,tmp}
export TMPDIR="$B/tmp" PYTHONDONTWRITEBYTECODE=1
for f in elite-published.fwsc pro-published.fwsc s1-906.pack inputs; do ln -s "$R/$f" "$B/$f"; done
ln -s "$R/src/tools" "$B/src/tools"
ln -s "$R/chicagofixed64diag/build" "$B/donor/build"
ln -s "$O/native-trial/build" "$B/candidate/build"
cp "$R/stage-room8-owner.py" "$R/witness-mixed-observer.sh" "$B/"
source "$R/env"
RUNNER="$R/emu/target/release/fm1-live"
printf 'runner '; sha256sum "$RUNNER"
printf 'objects '; sha256sum "$R/inputs/$K.objects"
for C in donor candidate; do
  python3 -B "$B/stage-room8-owner.py" stage "$C" pro "$K"
done
cmp "$R/packed-room-frame-noise-pro-$K/flash.bin" "$B/donor-pro-$K/flash.bin" >/dev/null && exit 4 || :
for C in donor candidate; do
  # Observe normal costed PC counts only between the key-on sequence and
  # the last half of the run. No guest edits or alternate timing mode.
  FM1_DNBOX_PC_COUNTS=12672000000:24192000000 DNBOX_FM1_LIVE="$RUNNER" REPLAY_VARIANT=plain02-ab \
    bash "$B/witness-mixed-observer.sh" "$C" pro "$K" 8500 0
done
test "$(du -sk "$B" | cut -f1)" -lt 22528
