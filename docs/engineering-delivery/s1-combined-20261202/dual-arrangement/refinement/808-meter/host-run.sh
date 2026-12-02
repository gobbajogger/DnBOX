#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
base=$(realpath "${1:?packed-byte base source}")
cand=$(realpath "${2:?fusion candidate source}")
flags=$(realpath "${3:?native flags file}")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
readarray -t cfgflags < <(tr '[:space:]' '\n' <"$flags" | grep .)
for o in 0 2; do
 n=0
 for t in "$base" "$cand"; do
   f="$t/firmware/src/dsp"
   cc "-O$o" -fno-fast-math -ffp-contract=off -DX0X_HOST "${cfgflags[@]}"       -I"$f" -I"$t/firmware/src" -I"$t/build/nightly-direct-elite/smk37-elite/gen"       "$here/check.c" "$f/drum808.c" "$f/x0x_param.c" -lm -o "$work/trial"
   "$work/trial" | sha256sum >"$work/$n.sha"
   n=$((n+1))
 done
 cmp "$work/0.sha" "$work/1.sha"
 cat "$work/1.sha"
done
