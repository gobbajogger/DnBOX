#!/bin/bash
set -euo pipefail
: "${JIELI_TOOLCHAIN:?point at the pinned native toolchain}"
for attempt in $(seq 1 200); do [ -x emu/target/release/fm1-live ] && [ -f combo-pro-p900-900-arp/flash.bin ] && break; sleep 2; done
test -x emu/target/release/fm1-live
test -f combo-pro-p900-900-arp/flash.bin
for model in elite pro; do
 for cfg in combo cand; do
  for p in p657-900 p291-291 p900-900-arp p620-900-arp p35-38-arp p827-827 p827-867; do
   echo "$cfg $model $p"
  done
 done
done | xargs -P 4 -n3 bash -c 'bash witness.sh "$@"' bench
