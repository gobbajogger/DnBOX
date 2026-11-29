#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
set -eu
cd "$(dirname "$0")/../.."
out=${1:-build/host/s1c-preset-publication}
mkdir -p "$out"
sh host/build_host.sh --generate-only >"$out/assets.log" 2>&1
export X0X_S1C=1 X0X_SYNTHONE_PATCH=1
. tests/host/original_build.sh

# Compile the real engine with a synchronous audio interrupt at the gate
# store. Allow a saved older source file to exercise the regression test.
cp firmware/src/app/engine.c "$out/engine.c"
python3 - "${S1_PRESET_PUBLICATION_SOURCE:-firmware/src/app/original_presets.inc}" "$out/original_presets.inc" <<'PY'
from pathlib import Path
import re
import sys

source = Path(sys.argv[1]).read_text()
source, count = re.subn(
    r"(?m)^([ \t]*)(bass_gate_pat\[[^\]\n]+\] = [^;\n]+;)$",
    r"\1\2\n\1s1_test_interrupt_after_gate_store();",
    source,
)
if count != 1:
    raise SystemExit(f"expected one bass preset gate store, found {count}")
Path(sys.argv[2]).write_text("void s1_test_interrupt_after_gate_store(void);\n" + source)
PY
set --
for source in $ORIGINAL_SOURCES; do
    if [ "$source" = firmware/src/app/engine.c ]; then
        source="$out/engine.c"
    fi
    set -- "$@" "$source"
done
${CC:-cc} -std=c11 -O1 -DX0X_HOST -DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1 \
    -D_POSIX_C_SOURCE=200809L -Ifirmware/src -Ifirmware/src/app -Ifirmware/src/dsp -Ibuild/gen \
    $ORIGINAL_FLAGS ${SAN_FLAGS:-} tests/host/s1c_preset_publication_test.c "$@" -lm -o "$out/test"
if [ -z "${S1_PACK:-}" ]; then
    S1_PACK="$out/s1.pack"
    python3 tools/pack_synthone_factory.py "$S1_PACK"
fi
"$out/test" "$S1_PACK"
