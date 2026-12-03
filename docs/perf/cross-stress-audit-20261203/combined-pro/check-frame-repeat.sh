#!/bin/bash
# Run after both exact captures finish. First run has retained lossless archive.
set -euo pipefail
f=$(realpath "$(dirname "$0")")
first=$1; repeat=$2; crop=$3; codec=$4
for base in dac.s16le dma.jsonl ram.bin; do
  gzip -cd "$first/$base.gz" | cmp - "$repeat/$base"
done
cmp <(gzip -cd "$first/run.log.gz" | grep -E '^(dnbox-stage |\[ *[0-9]+ ms\] usb )') \
    <(grep -E '^(dnbox-stage |\[ *[0-9]+ ms\] usb )' "$repeat/run.log")
python3 -B "$f/fixture.py" witness "$repeat/run.log" "$crop"
DNR3_CODEC="$codec" node "$f/probe.mjs" report 2 < "$repeat/run.log" > "$repeat/service-report.json"
DNR3_CODEC="$codec" node "$f/probe.mjs" receipt 2 < "$repeat/run.log" > "$repeat/service-strict.json"
