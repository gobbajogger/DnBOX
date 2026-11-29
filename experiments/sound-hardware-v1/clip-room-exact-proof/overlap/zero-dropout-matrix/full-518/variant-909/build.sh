#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
export DN_OUTPUT="$d/out" DN_SOURCE="$d/src" DN_TILE=256 DN_START=1   DN_EXTRA="-DDNBOX_S1_COMMIT_TILE=1 -DDNBOX_S1_PREFILL_LOWER=1 ${DN_EXTRA:-}"
WS=/workspace/scratch/3a7051e761a0
export JIELI_TOOLCHAIN=$WS/prereqs/toolchain AC79_SDK=$WS/prereqs/sdk SDK_LOCAL=$WS/prereqs/sdk
bash "$d/proof/overlap/zero-dropout-matrix/committed-tiles/build-repro.sh" pro "${1:?build tag}"
