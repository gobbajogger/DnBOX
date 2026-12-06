#!/bin/bash
set -euo pipefail
work="$(cd "$(dirname "$0")" && pwd)"
source /tmp/dnperf/env
s="$work/stock-5-24000"; o="$work/observer-5-24000"
elf="$R/packed-room-frame-noise/build/nightly-direct-pro/smk37/x0x.elf"
for f in dac.s16le dma.jsonl ram.bin;do
 gzip -t "$s/$f.gz" "$o/$f.gz"
 cmp <(gzip -dc "$s/$f.gz") <(gzip -dc "$o/$f.gz")
 printf 'MATCH %s\n' "$f"
done
cmp "$s/flash.bin" "$o/flash.bin"
printf 'MATCH flash.bin\n'
python3 -B "$D/check-load.py" "$R/layout/target-layout.bin" "$elf" <(gzip -dc "$o/ram.bin.gz") --programs 35 38 --roots 48 52 55 59 62 65 --arp-layout "$R/layout/live-arp-layout.bin" > "$o/terminal-load.json"
python3 -B /tmp/dnbox-heavy-coverage-worker/stress-contract/authored.py terminal "$o/terminal-load.json" > "$o/terminal-audit.json"
python3 - "$elf" "$o/ram.bin.gz" <<'PY' > "$o/native-timing.json"
import gzip, json, os, struct, subprocess, sys
d={s[3]:int(s[0],16) for x in subprocess.check_output([os.environ['DNBOX_NM'],'-nS',sys.argv[1]],text=True).splitlines() if len(s:=x.split())==4}
r=gzip.decompress(open(sys.argv[2],'rb').read())
w=lambda n,i=0:struct.unpack_from('<I',r,d[n]-0x1c00000+i*4)[0]
assert w('x0x_dbg')==0x44424731
print(json.dumps(dict(peak_us=w('x0x_dbg',2),firmware_xruns=w('audio_xruns'),guard_activations=w('eng_guard_count'))))
PY
