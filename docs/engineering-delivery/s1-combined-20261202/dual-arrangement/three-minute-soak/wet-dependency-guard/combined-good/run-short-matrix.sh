#!/bin/bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
nm=$1
shift
until test -x "$d/emu/target/release/fm1-live"; do sleep .3; done
for mode in "$@"; do
 case "$mode" in
  base) prof="$d/base/build/native-cost"; build="$d/native-build.log";;
  *) prof="$d/stacked/build/native-$mode"; build="$d/native-$mode.log";;
 esac
 (
  until test -s "$prof/x0x-smk37.fwsc" || grep -q 'ld failed' "$build"; do sleep .2; done
  test -s "$prof/x0x-smk37.fwsc"
  for order in 867-900 900-867; do
   bash "$d/launch.sh" "$nm" "$mode" "$order" >"$d/short-$mode-$order.log" 2>&1 &
   pairs+=("$!")
  done
  bad=0; for p in "${pairs[@]}"; do wait "$p" || bad=1; done; exit "$bad"
 ) &
 pids+=("$!")
done
bad=0; for p in "${pids[@]}"; do wait "$p" || bad=1; done; exit "$bad"
