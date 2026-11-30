#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
set -eu
cd "$(dirname "$0")/../.."
OUT=${1:-build/host/chicago-modulation-controls}
mkdir -p "$OUT"
python3 - <<'PY'
import hashlib
from pathlib import Path
path = Path('experiments/original_synth/modulation_private.h')
assert hashlib.sha256(path.read_bytes()).hexdigest() == '92c458c409830f95f06f6f0efd62f1b947fc234dc8adef279207da3588705609', 'original coefficient oracle changed'
PY
${CC:-cc} -O2 -std=c99 -Wall -Wextra -Werror -fno-fast-math -ffp-contract=off ${SAN_FLAGS:-} \
    -DORIGINAL_USE_SOFT_FMA -DX0X_FAST_FMA -Iexperiments/original_synth \
    tests/host/chicago_modulation_controls_test.c \
    experiments/original_synth/chicago_modulation.c \
    experiments/original_synth/fused_reference.c -lm -o "$OUT/test"
"$OUT/test"
