#!/bin/sh
set -eu
pin="${1:?pass the pinned tag33 s1c.c source file}"
python3 -B - "$pin" <<'PY'
from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
p=s[s.index('static inline __attribute__((always_inline)) float blep('):s.index('static inline __attribute__((always_inline)) float morph_body(')]
Path('stock.inc').write_text(p)
PY
cc -O2 -ffp-contract=off -fno-fast-math wave.c span.c -o wave
cc -O2 -fPIC -shared span.c -o span.so
python3 -B test.py
./wave
cc -O2 -ffp-contract=off -fno-fast-math pair.c span.c -lm -o pair
cc -O2 -ffp-contract=off -fno-fast-math -DRED pair.c span.c -lm -o pair-red
if ./pair-red; then echo "mutation should fail" >&2; exit 1; fi
./pair
rm pair pair-red
rm wave span.so stock.inc
