#!/bin/bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
src=$(realpath "${1:?source checkout}")
base=$(realpath "${2:?untouched breaks.c}")
trial=$(realpath "${3:?candidate breaks.c}")
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
cd "$src"
export ASAN_OPTIONS=detect_leaks=0:abort_on_error=1 UBSAN_OPTIONS=halt_on_error=1
f=(-std=c11 -Wall -Wextra -Werror -pedantic -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -ffp-contract=off -DX0X_HOST -DX0X_IMA_TABLES_DEFINE -I. -Ifirmware/src -Ifirmware/src/dsp)
# Exactly one TU owns shared LUT symbols. The standalone test uses extern.
gcc "${f[@]}" -DDNBOX_BRK_IMA_LEAF -c "$trial" -o "$tmp/leaf.o"
gcc "${f[@]}" -UX0X_IMA_TABLES_DEFINE "$here/check-transition.c" "$tmp/leaf.o" -o "$tmp/leaf"
"$tmp/leaf"
for test in breaks_renderer_equivalence_test breaks_renderer_adversarial_test; do
    python - "tests/host/$test.c" "$tmp/trace.c" <<'PYTEST'
from pathlib import Path
import sys
content=Path(sys.argv[1]).read_text()
for i in (0,1):
    content=content.replace('b->bank[%d].valid'%i,'breaks_bank(b,%d)->valid'%i)
Path(sys.argv[2]).write_text(content)
PYTEST
    gcc "${f[@]}" "$tmp/trace.c" "$base" -o "$tmp/base"
    gcc "${f[@]}" "$tmp/trace.c" "$trial" -o "$tmp/test"
    "$tmp/base" --trace "$tmp/base.raw" > "$tmp/base.log"
    "$tmp/test" --trace "$tmp/test.raw" > "$tmp/test.log"
    cmp "$tmp/base.log" "$tmp/test.log"
    cmp "$tmp/base.raw" "$tmp/test.raw"
    printf 'PASS %s %s bytes exact, ' "$test" "$(wc -c < "$tmp/test.raw")"
    sha256sum "$tmp/test.raw" | cut -d' ' -f1
done
