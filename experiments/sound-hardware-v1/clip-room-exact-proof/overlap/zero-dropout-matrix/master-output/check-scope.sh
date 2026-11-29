#!/bin/bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
python3 - "$d" <<'PY'
from pathlib import Path
import sys
d=Path(sys.argv[1])
def extract(s,a,b): return s[s.index(a):s.index(b,s.index(a))]
for file, name, start in [('engine-ref.c','old','    {   /* globals in registers'), ('src/firmware/src/app/engine.c','next','    {   /* Pack two frames')]:
    body=extract((d/file).read_text(),start,'    for (p = 0; p < NPARTS; p++)')
    with (d/'scope-parts.h').open('w' if name=='old' else 'a') as f:
        f.write(f'static void {name}(float *out_l,float *out_r,int32_t *out_lr,uint32_t n) {{\n    uint32_t i;\n{body}}}\n')
PY
for o in 0 2; do
    cc -std=c99 -O"$o" -Wall -Wextra -Werror -fno-fast-math -ffp-contract=off "$d/check-scope.c" -o "$d/check-scope"
    "$d/check-scope"
done
