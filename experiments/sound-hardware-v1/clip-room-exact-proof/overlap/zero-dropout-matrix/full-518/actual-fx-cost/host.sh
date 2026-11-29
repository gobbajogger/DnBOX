#!/bin/bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); b=$(realpath "$1"); c=$(realpath "$2"); s=$(realpath "$3")
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
cd "$s"
cp "$b" "$tmp/base.c"
python - "$c" "$tmp/test.c" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
for i,token in enumerate(('if (hz != v->coef_hz || q != v->coef_q) {','if (hz != v->coef_hz) {')):
 a=s.index(token); z=s.index('\n        }',a)
 s=s[:a]+f'++bp_req[{i}];\n        '+s[a:z]+f'\n        }} else {{ ++bp_hits[{i}];'+s[z:]
s=s.replace('#define SR ', 'uint32_t bp_req[2], bp_hits[2];\n#define SR ',1)
Path(sys.argv[2]).write_text(s)
PY
for opt in -O0 -O2; do
 f=("$opt" -std=c11 -DX0X_HOST -ffp-contract=off -fno-fast-math -Ifirmware/src -Ifirmware/src/dsp -Ibuild/gen)
 cc "${f[@]}" -c "$tmp/base.c" -o "$tmp/base.o"
 cc "${f[@]}" -c "$tmp/test.c" -o "$tmp/test.o"
 nm -g --defined-only "$tmp/test.o" | awk 'NF==3{print $3,"trial_"$3}' > "$tmp/names"
 objcopy --redefine-syms "$tmp/names" "$tmp/test.o"
 cc "${f[@]}" "$d/check.c" "$tmp/base.o" "$tmp/test.o" firmware/src/dsp/x0x_param.c -lm -o "$tmp/check"
 "$tmp/check"
done
