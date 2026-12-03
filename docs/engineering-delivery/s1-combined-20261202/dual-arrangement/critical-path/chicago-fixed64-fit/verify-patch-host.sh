#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
src=/tmp/dnperf/packed-room-frame-noise
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
cp native/tools/gen_chicago_fast32.py "$tmp"
ln -s "$src/tools/chicago_fast32_minimax.json" "$tmp/"
python - "$tmp" "$src" <<'PY'
from pathlib import Path
import sys
p,src=map(Path,sys.argv[1:])
sys.path.insert(0,str(p))
import gen_chicago_fast32
for mode in (False,True):
    gen_chicago_fast32.generate(src/'experiments/original_synth/chicago_packed_private.h',
        p/('fixed' if mode else 'stock'),fold_lo=True,fixed64=mode)
PY
for x in a e; do
    cmp "$tmp/stock/p_$x.h" "$src/build/nightly-direct-pro/smk37/gen/p_$x.h"
    cmp "$tmp/fixed/p_$x.h" "fixed/p_$x.h"
done
cat > "$tmp/main.c" <<'C'
#include <stdint.h>
#include <stdio.h>
#include "chicago_packed.h"
#include "binary32_math.h"
static int write_u32(uint32_t u) {
    unsigned char b[]={u,u>>8,u>>16,u>>24};
    return fwrite(b,1,sizeof b,stdout)==sizeof b;
}
int main(void) {
    for(unsigned i=0;i<=16384;i++){
        float a,e;
        if (!original_chicago_packed_lookup(NULL,i,&a,&e) ||
            !write_u32(original_math_bits(a)) || !write_u32(original_math_bits(e))) return 1;
        /* Hit the per-index cache as well. */
        float a2,e2;
        if (!original_chicago_packed_lookup(NULL,i,&a2,&e2) ||
            original_math_bits(a2)!=original_math_bits(a) ||
            original_math_bits(e2)!=original_math_bits(e)) return 1;
    }
}
C
for mode in stock fixed; do
    test "$mode" != stock && tag=1 || tag=0
    ${CC:-cc} -std=c11 -O1 -g -Wall -Wextra -Werror \
      -fsanitize=address,undefined -fno-omit-frame-pointer -fno-pie -no-pie \
      -DX0X_CHICAGO_FAST32=1 -DX0X_CHICAGO_FOLD_RESIDUAL_MIN=1 -DDNBOX_DIAG_CHICAGO_TABLE_FIXED64="$tag" \
      -I "$tmp/$mode" -I "$src/experiments/original_synth" \
      "$tmp/main.c" native/experiments/original_synth/chicago_packed.c -o "$tmp/$mode-check"
    ASAN_OPTIONS=detect_leaks=0 "$tmp/$mode-check" > "$tmp/$mode.raw"
done
cmp "$tmp/stock.raw" "$tmp/fixed.raw"
python - "$tmp/fixed.raw" "$src" <<'PY'
from pathlib import Path
import donor,struct,sys
raw=Path(sys.argv[1]).read_bytes()
a,e=(donor.inputs(Path(sys.argv[2]),n)[1] for n in 'ae')
expected=struct.pack('<32770I',*(row for pair in zip(a,e) for row in pair))
assert raw==expected
print('PASS patched native-source branch (host C only): both packs, original words, cache hits; ASan/UBSan')
PY
