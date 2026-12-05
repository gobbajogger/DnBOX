#!/bin/bash
set -euo pipefail
export DNBOX_NM="$JIELI_TOOLCHAIN/pi32v2/bin/nm"
d=src/docs/engineering-delivery/s1-combined-20261202/dual-arrangement
for f in */witness-0-8500/ram.bin; do
 trial=${f%%/*}
 IFS=- read -r cfg model a b arp <<<"$trial"
 [[ "$a" != pchi && "$b" != chi ]] || continue
 tag=smk37; [ "$model" != elite ] || tag=smk37-elite
 opt=(); [ -z "$arp" ] || opt=(--arp-layout layout/live-arp-layout.bin)
 printf '%s ' "$trial"
 python3 "$d/check-load.py" layout/target-layout.bin "$cfg/build/nightly-direct-$model/$tag/x0x.elf" "$f" --programs "${a#p}" "$b" --roots 48 52 55 59 62 65 "${opt[@]}"
done
