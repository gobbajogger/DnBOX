#!/bin/bash
set -eu
cd "$1"
root=$(cd "$(dirname "$0")" && pwd)
: "${JIELI_TOOLCHAIN:?set JIELI_TOOLCHAIN to the pinned toolchain}"
: "${AC79_SDK:?set AC79_SDK to the pinned SDK}"
export JIELI_TOOLCHAIN AC79_SDK JIELI_DOCKER=0 X0X_S1C=1 X0X_SYNTHONE_PATCH=1 X0X_DEV_PADCAL=0 X0X_FITTAB_IN_APP=1 X0X_FITTAB_RODATA=1
export X0X_JOBS="${X0X_JOBS:-4}" X0X_GEN_CACHE="${X0X_GEN_CACHE:-$root/gen-cache}"
dsp=docs/engineering-delivery/synth-one-realtime-handoff/guarded-dsp
model="$2"
python3 -B "$dsp/build-diagnostic.py" "$model" --profile "nightly-direct-$model" --flags "${DNBOX_FLAGS:-docs/sound/synthone-idle-20261130/native/nightly-direct-flags.txt}" --settings "$dsp/realtime-playback/direct-settings.json" --nightly-version 0.0.31
