#!/bin/bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
reference=$(realpath "$1")
candidate=$(realpath "$2")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
python3 - "$reference" "$candidate" <<'PY'
from pathlib import Path
import re,sys
for mode,root in zip(('reference','stack'),sys.argv[1:]):
    text=Path(root,'firmware/src/dsp/fxbus.c').read_text()
    names=set(re.findall(r'^\w[\w *]*\b(fxbus_\w+)\(',text,re.M))|{'x0x_fx_beats','fxbus_process_st'}
    prefix='\n'.join('#define '+n+' '+mode+'_'+n for n in sorted(names))
    Path(mode+'.c').write_text(prefix+'\n'+text+'\nvoid '+mode+'_render(fxbus_t*f,const float*in,float*l,float*r,int n) {fx_reverb(f,in,l,r,n);}\n')
PY
h="$reference/firmware/src"
python3 "$reference/tools/gen_drum_samples.py" "$work/x0x_drum_samples.h" >/dev/null
f=(-std=c11 -O2 -DX0X_HOST=1 -ffp-contract=off -fno-fast-math -ffunction-sections -fdata-sections "-I$h/dsp" "-I$h" "-I$h/../hal" "-I$work")
cc "${f[@]}" -c reference.c -o reference.o
cc "${f[@]}" -DDNBOX_DIAG_LINEAR_VERB=1 -c stack.c -o stack.o
cc "${f[@]}" "$d/reverb-parity.c" reference.o stack.o "$h/dsp/drum909.c" -Wl,--gc-sections -lm -o test
./test
