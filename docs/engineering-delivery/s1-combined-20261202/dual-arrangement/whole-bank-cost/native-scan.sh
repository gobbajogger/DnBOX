#!/bin/bash
set -euo pipefail
R=$(cd "$(dirname "$0")/.." && pwd)
source "$R/env"
manifest=$1
cfg=$2
phase=$3
seconds=$4
# Case duration must include the same note-on and tested post-onset window.
while read -r p; do
 test -n "$p" || continue
 if [ ! -s "inputs/p$p-chi.objects" ]; then costscan/project-scan 2 0 2 "inputs/p$p-chi.objects" s1-906.pack 1 "$p" 85 >/dev/null; fi
done < "$manifest"
for m in elite pro; do python3 stage-mixed.py stage "$cfg" "$m"; done
export cfg phase seconds R
(
 while read -r p; do
  test -n "$p" || continue
  for m in elite pro; do printf '%s %s\n' "$p" "$m"; done
 done < "$manifest"
) | xargs -r -P6 -n2 bash -c '
 set -eu
 cd "$R"
 case=p$1-chi
 m=$2
 dir="$cfg-$m-$case/witness-$phase-$seconds"
 if [ ! -s "$dir/ram.bin" ]; then
  if [ -e "$dir" ]; then mv "$dir" "$dir.incomplete.$BASHPID"; fi
  bash witness-mixed.sh "$cfg" "$m" "$case" "$seconds" "$phase"
 fi
 tag=smk37; [ "$m" != elite ] || tag=smk37-elite
 features="$R/src/docs/engineering-delivery/s1-combined-20261202/dual-arrangement/coverage/preset-features.csv"
 voices=$(grep "^$1,0," costscan/onsetsplit.csv | cut -d, -f3)
 python3 costscan/check-scan.py "layout/target-layout.bin" "$cfg/build/nightly-direct-$m/$tag/x0x.elf" "$dir/ram.bin" --programs "$1" 0 --roots 48 52 55 59 62 65 --features "$features" --voices "$voices" >"$dir/load-proof.json"
' _
