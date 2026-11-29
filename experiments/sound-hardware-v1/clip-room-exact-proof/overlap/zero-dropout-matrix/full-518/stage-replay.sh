#!/usr/bin/env bash
set -euo pipefail
S=$(realpath "$1"); pkg=$(realpath "$2"); ctl=$(realpath "$3"); seed=$(realpath "$4")
project=$(realpath "$5"); emu=$(realpath "$6"); out=$(realpath -m "$7")
mkdir "$out"
sha256sum "$pkg" "$ctl" "$seed" "$project" "$emu" > "$out/inputs.sha256"
PYTHONPATH="$S/tools:$S/experiments/sound-hardware-v1/selected-native" python3 - "$out" "$pkg" "$ctl" "$seed" "$project" "$S/assets/factory-breaks" <<'PY'
import sys,wave,struct,hashlib
from pathlib import Path
from add_ctl import add
from fm1_rescue import package_flash_image
from run import install_project
from sampleio import SLOT_DATA_OFF,user_slot
o,p,c,s,j,assets=map(Path,sys.argv[1:])
fw=add(p.read_bytes(),c.read_bytes()); (o/'bench.fwsc').write_bytes(fw)
nor=bytearray(s.read_bytes()); payload=package_flash_image(fw)
assert len(nor)==0x100000 and len(payload)==0x9d000
nor[:0x9d000]=payload
nor[0x9d000:0xab000]=b'\xff'*0xe000
install_project(nor,j.read_bytes())
with wave.open(str(assets/'909FL.wav')) as f:
    assert (f.getnchannels(),f.getsampwidth(),f.getframerate())==(1,2,44100)
    frames=list(struct.unpack('<88200h',f.readframes(88200)))
header,data=user_slot('909FL',[(frames,60,0,127)],44100,0xf000)
assert data == (assets/'909FL.adpcm').read_bytes()[:len(data)]
assert hashlib.sha256(data).hexdigest()=='2168966f2a74152e7cc8342c2159eb17f05bef420ea4cfde7e357cbb905a7484'
nor[0xd6000:0xe5000]=b'\xff'*0xf000
nor[0xd6000:0xd6000+len(header)]=header
nor[0xd6000+SLOT_DATA_OFF:0xd6000+SLOT_DATA_OFF+len(data)]=data
(o/'flash.bin').write_bytes(nor)
PY
cd "$out"
sha256sum bench.fwsc flash.bin >> inputs.sha256
env -i PATH="$PATH" HOME="$PWD" TMPDIR="$PWD" FM1_STRICT=1 FM1_NO_SKIP=1 FM1_DUMPRAM=ram.bin FM1_BENCH_KEYS='3550:SEQPLAY,3600:SEQPLAY^' FM1_USB_SEND='4400:913058;4403:913458;4406:913758;4409:913b58;4412:913e58;4415:914158' "$emu" --fwsc bench.fwsc --mhz 360 --usb --lcd-only --shot 8000 --record - --flash flash.bin >/dev/null 2>run.log
