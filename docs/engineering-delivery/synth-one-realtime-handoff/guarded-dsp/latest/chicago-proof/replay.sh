#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
scratch=/workspace/scratch
fixtures=$scratch/dnbox-native-sdk/wet-518-retime-qualification
python3 publish.py
for arm in candidate control rollback; do
 (
  p=$PWD/proof/$arm
  s=$scratch/dnbox-heavy-zero-next/live-arp/replay.py
  rc=0
  DNBOX_TIMING_MAP="$p/timing.map" PYTHONPATH="$fixtures" python3 "$s" "$PWD/tree" "$scratch/dnbox-per-core-service/target/release/fm1-live" "$p/x0x.elf" "$p/stage" "$p/run" --offsets 0 --layout "$scratch/dnbox-s1-lowcut-kernel/candidate-elite/layout.bin" --dma-witness --diagnostic-full-tail >"$p/replay.log" 2>&1 || rc=$?
  [[ $rc == 1 && -s $p/run/report.json ]]
 ) &
 pids+=( "$!" )
done
for pid in "${pids[@]}"; do wait "$pid"; done
