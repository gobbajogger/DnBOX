#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-only
# Compare the optimized render against unconditional pitch refresh. Pass additional
# bank packs as arguments to exercise locally owned or qualification imports.
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
packs=()
for pack in "$@"; do packs+=("$(realpath "$pack")"); done
cd "$root"
src=firmware/src/dsp/s1c
python3 - "$src/s1c.c" "$out/baseline.c" <<'PYTHON'
from pathlib import Path
import sys

source = Path(sys.argv[1]).read_text()
admission = """    const unsigned pitch_frames = !nmoving && !mono && P(LPITCH) == 0.0f &&
                                  P(LDET) == 0.0f ? S1C_KR : n;"""
if source.count(admission) != 1:
    raise SystemExit("Expected exactly one compact pitch refresh admission in s1c.c")
Path(sys.argv[2]).write_text(source.replace(admission, "    const unsigned pitch_frames = n;"))
PYTHON
python3 tools/pack_synthone_factory.py "$out/factory.pack"
flags=(-O2 -std=c11 -DX0X_HOST=1 -DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=0
       -ffp-contract=off -fno-fast-math -ffunction-sections -fdata-sections
       -Ifirmware/src "-I$src")
for mode in serial worker; do
    if [[ $mode == worker ]]; then flags+=(-DS1_VOICE_WORKER_TEST=1); fi
    "${CC:-cc}" "${flags[@]}" -c "$out/baseline.c" -o "$out/baseline.o"
    "${CC:-cc}" "${flags[@]}" -c "$src/s1c.c" -o "$out/candidate.o"
    nm -g --defined-only "$out/candidate.o" | awk 'NF==3 {print $3,"candidate_"$3}' > "$out/rename"
    objcopy --redefine-syms "$out/rename" "$out/candidate.o"
    "${CC:-cc}" "${flags[@]}" tests/host/s1c_pitch_invariants.c \
        "$out/baseline.o" "$out/candidate.o" firmware/src/app/s1c_part.c \
        "$src/s1u.c" "$src/s1c_front.c" firmware/src/dsp/s1pack/s1pack.c \
        -lm -Wl,--gc-sections -o "$out/check"
    for pack in "$out/factory.pack" "${packs[@]}"; do
        echo "$mode $pack"
        "$out/check" "$pack"
    done
done
