#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
base=$(realpath "$1"); candidate=$(realpath "$2"); src=$(realpath "$3");
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
cd "$src"
cat "$base" >"$work/base.c"
python - "$candidate" "$work/test.c" <<'PY'
from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
a=s.index('static void bank_block(')
pos=s.index('\n{',a)
s=s[:pos+2]+s[pos+2:].replace('\n    uint32_t dt[6];','\n    plateau_total += (unsigned)m;\n    uint32_t dt[6];',1)
s=s[:a]+s[a:].replace('b->drift_cnt -= 4;','b->drift_cnt -= 4;\n                plateau_admitted += 4;',1)
s='unsigned long long plateau_total, plateau_admitted;\n'+s
Path(sys.argv[2]).write_text(s)
PY
for x in base test; do
cat >> "$work/$x.c" <<'C'
void bank_oracle(d8_bank_t *b,float *bus,float *pair,int n,int c) { bank_block(b,bus,pair,n,c); }
void bank_tune(d8_bank_t *b,float r) { bank_ratio(b,r); }
C
done
for opt in -O0 -O2; do
f=("$opt" -std=c11 -DX0X_HOST -ffp-contract=off -fno-fast-math -Ifirmware/src -Ifirmware/src/dsp -Ibuild/gen)
cc "${f[@]}" -c "$work/base.c" -o "$work/base.o"
cc "${f[@]}" -c "$work/test.c" -o "$work/test.o"
nm -g --defined-only "$work/test.o" | awk 'NF==3{print $3,"trial_"$3}' > "$work/map"
objcopy --redefine-syms "$work/map" "$work/test.o"
cc "${f[@]}" "$d/check-bank.c" "$work/base.o" "$work/test.o" firmware/src/dsp/x0x_param.c -lm -o "$work/bank"
"$work/bank"
done
