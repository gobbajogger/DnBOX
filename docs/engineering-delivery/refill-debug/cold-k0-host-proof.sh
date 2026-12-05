#!/usr/bin/env bash
set -euo pipefail
original=$(realpath "${1:?original s1c.c}")
candidate=$(realpath "${2:?candidate s1c.c with isolated leaf patch}")
test_c="$(realpath "$(dirname "$0")/host-check.c")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cp "$test_c" "$work/host-check.c"
cd "$work"
python3 - "$original" "$candidate" <<'PY'
from pathlib import Path
import re, sys
for label, path in zip(('original','cold_leaf'),sys.argv[1:]):
    s=Path(path).read_text()
    s=s[s.index('static inline __attribute__((always_inline)) float blep('):s.index('static inline __attribute__((always_inline)) float morph_body(')]
    for sym in ('shape','shape_morph','shape_morph_plain','morph_decode','morph_decoded','blep','intedge_quiet'):
        s=re.sub(r'\b'+sym+r'\b',label+'_'+sym,s)
    Path(label+'.inc').write_text(s)
PY
cc -std=c11 -O2 -Wall -Wextra -Wno-unknown-pragmas -fno-fast-math -ffp-contract=off -fsanitize=undefined host-check.c -o host-check -lm
./host-check
