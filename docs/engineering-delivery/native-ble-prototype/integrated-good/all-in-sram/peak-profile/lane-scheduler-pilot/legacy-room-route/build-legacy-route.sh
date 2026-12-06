#!/bin/bash
set -euo pipefail
d=$(realpath "${DNBOX_RECOVERY_LAB:-/tmp/dnbox-room-native}")
l=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
export JIELI_TOOLCHAIN="$(realpath "${JIELI_TOOLCHAIN:?verified 20260730.1 root}")"
export AC79_SDK="$(realpath "${AC79_SDK:?verified V1.2.14 root}")"
export X0X_S1C=1 X0X_SYNTHONE_PATCH=1 X0X_FITTAB_IN_APP=1 X0X_FITTAB_RODATA=1
export DNBOX_LOCAL_S1_906_PACK="$d/fixture/s1-906.pack" DNBOX_LOCAL_FIVE_BREAKS="$d/fixture"
export X0X_GEN_CACHE="$d/cache" PYTHONDONTWRITEBYTECODE=1
cd "${DNBOX_ROUTE_SOURCE:-$l/source}"
python3 docs/engineering-delivery/synth-one-realtime-handoff/guarded-dsp/build-diagnostic.py pro \
    --profile lane-legacy-room --flags "$l/legacy-fit-flags.txt" \
    --settings docs/engineering-delivery/native-ble-prototype/integrated-good/recovered-restack/matched-settings.json
