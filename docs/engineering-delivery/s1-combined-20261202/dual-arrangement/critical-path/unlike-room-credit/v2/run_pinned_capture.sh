#!/bin/bash
set -euo pipefail
r=/tmp/dnperf
work="$r/room-credit-capture-worker"
cfg=packed-room-frame-noise
name="$cfg-pro-p657-900-directpair"
: "${DNBOX_FM1_LIVE:?path to the separately built patched fm1-live}"
: "${JIELI_TOOLCHAIN:?source /tmp/dnperf/env}"
mkdir -p "$work/$name"
ln -sfn "$r/$cfg" "$work/$cfg"
for f in flash.bin run.fwsc; do
    ln -sfn "$r/$name/$f" "$work/$name/$f"
done
cp "$r/witness-mixed-observer.sh" "$work/witness-mixed-observer.sh"
FM1_DNBOX_ROOM_CREDIT=12672000000:24480000000 FM1_DNBOX_STAGE_WORDS=1c7c0e8:4,1c7c0dc:4 REPLAY_VARIANT=room-capture-v2 \
    bash "$work/witness-mixed-observer.sh" "$cfg" pro p657-900-directpair 8500 0
