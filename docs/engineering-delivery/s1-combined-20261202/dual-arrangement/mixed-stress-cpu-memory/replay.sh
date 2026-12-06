#!/bin/bash
set -euo pipefail
out0=$(cd "${STRESS_WORK:?set writable case folder}" && pwd)
R=$(cd "${R:?set fixture workspace containing src and published packs}" && pwd)
export R
here=$(cd "$(dirname "$0")" && pwd)
stage="${STAGE_PY:?set path to pinned one-case stage-one.py}"
P="${TAG33_ROOT:?set checkout containing pinned Pro package and ELF}"
runner="${CALIBRATED_RUNNER:?set executable pinned fm1-live}"
e="$P/build/nightly-direct-pro/smk37/x0x.elf"
: "${DNBOX_NM:?set Pi32 nm}"
[[ $(sha256sum "$e" | cut -d' ' -f1) == 2c05d9eeee8788c4635182b7fa840e52ba7a93e3a801a3913d1482e68a524482 ]]
[[ $(sha256sum "$runner" | cut -d' ' -f1) == 4e7f62ad54bdcacf4dbdd4d8384de1c47350565043f39f64b0640bf59ac1277b ]]
abuf=$("$DNBOX_NM" -nS "$e" | awk '$NF=="abuf"{print $1}')
tape='4400:913058;4400:923058;4403:913458;4403:923458;4406:913758;4406:923758;4409:913b58;4409:923b58;4412:913e58;4412:923e58;4415:914158;4415:924158'
keys='3550:SEQ PLAY,3600:SEQ PLAY^'
if [[ "${PHASE:-0}" == 5 ]]; then tape=$(sed -E 's/4400:/4405:/g;s/4403:/4408:/g;s/4406:/4411:/g;s/4409:/4414:/g;s/4412:/4417:/g;s/4415:/4420:/g' <<<"$tape"); keys='3555:SEQ PLAY,3605:SEQ PLAY^'; fi
for pair; do
  out="$out0/$pair"
  mkdir -p "$out/run/work"
  DNPERF_STAGE_ROOT="$R" python3 -B "$stage" stage "$P" pro --project "$out0/$pair.objects" --output-dir "$out/stage"
  if [[ "$pair" != 900-867 ]] && cmp -s "$out/stage/run.fwsc" "$out0/900-867/stage/run.fwsc"; then ln -sfn "$out0/900-867/stage/run.fwsc" "$out/stage/run.fwsc"; fi
  cd "$out/run"; cp "$out/stage/flash.bin" flash.bin; mkfifo pcm ram
  python3 -B -c 'import hashlib,json,sys; h=hashlib.sha256(); n=0
while b:=sys.stdin.buffer.read(65536): h.update(b); n+=len(b)
print(json.dumps(dict(pcm_sha256=h.hexdigest(),pcm_bytes=n)))' <pcm >pcm-comparison.json & p=$!
  gzip -1c <ram >ram.bin.gz & g=$!
  trap 'kill "$p" "$g" 2>/dev/null || :' EXIT
  env FM1_STRICT=1 FM1_NO_SKIP=1 FM1_BENCH_KEYS="$keys" FM1_USB_SEND="$tape" FM1_DUMPRAM="$PWD/ram" FM1_DNBOX_PCM="$PWD/pcm" FM1_DNBOX_DMA_TRACE="$PWD/dma.jsonl" FM1_DNBOX_ABUF="$abuf" "$runner" --fwsc "$out/stage/run.fwsc" --flash flash.bin --mhz 360 --shot 8500 --usb --lcd-only >console.log 2>run.log
  wait "$p"; wait "$g"; trap - EXIT; rm pcm ram; gzip -1 dma.jsonl
  grep -q 'flash: 0 erases / programs' console.log
  cmp flash.bin "$out/stage/flash.bin"; rm flash.bin; ln -s "$out/stage/flash.bin" flash.bin
  python3 -B "$here/score.py" "$e" "$out" "$tape" >"$out/score.json"
  python3 -B - "$out/score.json" "$pair" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]));print(sys.argv[2],d['peak_us'],d['guard'],d['xrun'],d['dma']['dma_failed_edge_count'],d['dma']['dma_scored_halves'],flush=True)
PY
  rm flash.bin
  xz -1 --keep "$out/stage/flash.bin"
  xz -dc "$out/stage/flash.bin.xz" | cmp - "$out/stage/flash.bin"
  rm "$out/stage/flash.bin"
done
