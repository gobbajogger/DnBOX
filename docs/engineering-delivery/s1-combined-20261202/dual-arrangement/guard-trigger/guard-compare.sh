#!/bin/bash
set -euo pipefail
for p in intedge-*-*/traced-0-8500; do
 [[ -d "$p" ]] || continue
 q=${p%traced-0-8500}witness-0-8500
 [[ -f "$q/dac.s16le" && -f "$p/dac.s16le" ]] || continue
 for f in dac.s16le dma.jsonl ram.bin flash.bin; do cmp "$p/$f" "$q/$f"; done
 echo "${p%/*}: PCM/DMA/RAM/NOR byte-identical"
done
