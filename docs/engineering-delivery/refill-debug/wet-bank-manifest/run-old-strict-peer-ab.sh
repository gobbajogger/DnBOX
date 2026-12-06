#!/bin/bash
set -euo pipefail
d="$(cd "$(dirname "$0")" && pwd)"
cd "$d"
(
flock 9
echo '4e27cbd65e6b5643f7f25978fa6b8e263f7d037e72cca3465dd5e52205eeaa13  emu/target/release/fm1-live-strict-peer' | sha256sum -c
for lane in 867 900; do
    for arm in stock candidate; do
        bash replay-old-strict-peer.sh "$arm" "$lane"
    done
done
python3 -B score-old-strict-peer.py 867 900 >old-strict-peer-ab-receipt.jsonl
sha256sum old-strict-peer-ab-receipt.jsonl
jq -c '{lane,peak:[.stock.peak_us,.candidate.peak_us],late:[.stock.late,.candidate.late],miss:[.stock.dma_failed_edge_count,.candidate.dma_failed_edge_count],guard:[.stock.guard,.candidate.guard],first_pcm_half_diff}' old-strict-peer-ab-receipt.jsonl
) 9>>bank-shard.lock
