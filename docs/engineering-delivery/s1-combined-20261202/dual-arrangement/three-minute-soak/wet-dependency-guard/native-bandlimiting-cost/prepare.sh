#!/bin/bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
pr=$1
export JIELI_TOOLCHAIN="$pr/toolchain" AC79_SDK="$pr/sdk" X0X_JOBS=3 X0X_GEN_CACHE="$d/cache" X0X_S1C=1 X0X_FITTAB_IN_APP=1 X0X_FITTAB_RODATA=1 X0X_SYNTHONE_PATCH=1
cd "$d/base"
x=docs/engineering-delivery/s1-combined-20261202/dual-arrangement/three-minute-soak/wet-dependency-guard/exact-control-reuse
cp "$x/"{stage.py,smoke.sh,score.py,dma_score.py,direct-settings.json,fixture.c} "$d/fixture"
grep -v 'DNBOX_DIAG_S1_EXACT_CRUSH_CLOCK=' "$x/crush-native-flags.txt" > "$d/fixture/native-flags.txt"
grep -F 'DNBOX_DIAG_S1_EXACT_CRUSH_CLOCK=' "$x/crush-native-flags.txt" >/dev/null
python3 -B - "$d" <<'PY'
import hashlib,sys
from pathlib import Path
d=Path(sys.argv[1])
ns={'__file__':str(d/'fixture/stage.py')}
exec((d/'fixture/stage.py').read_text().split('raw=Path(sys.argv[1])')[0],ns)
p=ns['parts']((d/'fixture/published-pro.fwsc').read_bytes())
pack=(p[104]+p[105])[:85380]
assert hashlib.sha256(pack).hexdigest()=='d5e003e878ab46d6051d6cff16be557fbdfde7fccaa9255e4217bb5ffb51fa43'
(d/'fixture/s1-906.pack').write_bytes(pack)
PY
(
 b=docs/engineering-delivery/synth-one-realtime-handoff/guarded-dsp
 python3 -B "$b/build-diagnostic.py" pro --profile native-cost --settings "$d/fixture/direct-settings.json" --flags "$d/fixture/native-flags.txt"
)> "$d/native-build.log" 2>&1 & a=$!
(
 sh host/build_host.sh --generate-only
 . tests/host/original_build.sh
 flags="-std=c11 -O1 -DX0X_HOST -DX0X_SYNTHONE_PATCH=1 -DX0X_S1C=1 -DDNBOX_DIAG_S1_906_SPLIT=1 -DDNBOX_S1_906_BREAK1_SIZE=0x10000u -DDNBOX_S1_906_BREAK2_SIZE=0xD000u -D_POSIX_C_SOURCE=200809L -I. -Ifirmware/src -Ifirmware/src/app -Ifirmware/src/dsp -Ibuild/gen"
 cc $flags $ORIGINAL_FLAGS "$d/fixture/fixture.c" $ORIGINAL_SOURCES -lm -o "$d/fixture/make-project"
 for p in 867 900; do
  q=$((1767-p))
  rm -f "$d/fixture/$p-$q.objects"
  DNBOX_FIXTURE_PRESET_B="$q" "$d/fixture/make-project" 2 2 2 "$d/fixture/$p-$q.objects" "$d/fixture/s1-906.pack" 1 "$p" 85
 done
 sha256sum "$d/fixture/"*.objects
)> "$d/fixture-build.log" 2>&1 & b=$!
wait "$a";wait "$b"
