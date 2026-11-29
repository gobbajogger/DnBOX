#!/bin/bash
set -euo pipefail
tag=$1
flags=$2
R=${DNBOX_INPUTS:-/workspace/scratch/3a7051e761a0}
H=${DNBOX_HANDOFF:-/tmp/s1-continue/handoff}
B="$PWD/source/build/$tag"
for i in $(seq 1 80); do test -s "$B/x0x-smk37.fwsc" && break; sleep 1; done
test -s "$B/x0x-smk37.fwsc"
cp "$B/x0x-smk37.fwsc" "$B/smk37/"
python3 "$H/fixture/stage.py" source pro "$tag-stage" --model-build "$B/smk37"
rc=0
python3 "$H/fixture/replay-live-arp.py" source "$R/restored-gate/fm1-live-ba83317a" "$B/smk37/x0x.elf" "$tag-stage" "$tag-replay" --layout "$H/fixture/target-layout.bin" --offsets 0 --diagnostic-full-tail > "$tag.json" || rc=$?
test "$rc" = 1
python3 -c 'import json,sys;x=json.load(open(sys.argv[1])); assert x["load_verified"] and x["seed_intact"]; print({k:x[k] for k in ("peak_callback_us","audio_xruns","nonzero_same_bank_repeats")})' "$tag.json"
