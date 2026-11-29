#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
# Run from the prepared C23 source (candidate.patch plus d9-spec.patch).
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
gen=$(realpath "${1:?pass the matching generated-header directory}")
[ -r "$gen/x0x_drum_samples.h" ] && [ -r "$gen/x0x_drum_tables.h" ]
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
python3 - "$tmp" <<'PY'
from pathlib import Path
import re
import sys

dst = Path(sys.argv[1])
src = Path("firmware/src/dsp/drum909.c")
old = re.sub(r"^#define X0X_(DRUM|IMA)_TABLES_DEFINE.*\n", "", src.read_text(), flags=re.M)
(dst / "reference.c").write_text(old.replace('"../x0x_cold.h"', '"x0x_cold.h"'))
names = set(re.findall(r"\b(drum909_\w+)\s*\(", src.with_suffix(".h").read_text()))
(dst / "rename.h").write_text("".join(f"#define {n} ref_{n}\n" for n in sorted(names | {"x0x_dist_names"})))
PY
for opt in 0 2; do
    set -- "-O$opt" -std=c99 -DX0X_HOST -ffp-contract=off -fno-fast-math -fno-builtin \
        -Ifirmware/src -Ifirmware/src/dsp -Ifirmware/hal "-I$gen"
    "${CC:-cc}" "$@" -include "$tmp/rename.h" -c "$tmp/reference.c" -o "$tmp/ref.o"
    "${CC:-cc}" "$@" -DDNBOX_DIAG_D9_COMPACT_SPEC=1 -c firmware/src/dsp/drum909.c -o "$tmp/compact.o"
    for test in tests/host/drum909_emit_equivalence.c "$here/metadata-test.c"; do
        "${CC:-cc}" "$@" "$test" firmware/src/dsp/x0x_param.c "$tmp/ref.o" "$tmp/compact.o" -lm -o "$tmp/verify"
        "$tmp/verify"
    done
done
