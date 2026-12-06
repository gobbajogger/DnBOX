#!/bin/bash
# One private Pro fit/link trial; no playback, no writes to shared source trees.
set -euo pipefail
O=$(cd "$(dirname "$0")" && pwd)
R=/tmp/dnperf
BASE=$R/packed-room-frame-noise
DONOR=$R/chicagofixed64diag
TRIAL=$O/native-trial
FLAGS_BASE=$R/packed-room-frame-noise-owner/flags.txt
export TMPDIR="$O/tmp" PYTHONDONTWRITEBYTECODE=1
[[ -f "$TRIAL/.plain02-owner" && ! -L "$TRIAL/build" ]]
[[ "$(du -sk "$TRIAL"|cut -f1)" -lt 14336 ]]
[[ "$(df -Pk "$O"|awk 'NR==2{print $4}')" -ge 23000 ]]
base="$DONOR/build/nightly-direct-pro/smk37"
[[ "$(sha256sum "$base/x0x.elf" | cut -d' ' -f1)" == 66ed4ea702912ee3a16dff32c12a97956d8b7949125ad32369870c96e943e339 ]]
files=(tools/build.py tools/gen_chicago_fast32.py experiments/original_synth/chicago_packed.c)
pins=(eb0002304cbfc4f667694eafa7f172ac854ff8828709ed877131395332d9bc57 7bca329e4b443f113c14df938dbda8021987536d1c8a8fadf9e9d3f3758a0374 2ec843145344573652f2ee72ad51039efc3d0ec95ee829e1144131079488f94e)
for i in 0 1 2; do
  f=${files[$i]}
  [[ "$(sha256sum "$DONOR/$f" | cut -d' ' -f1)" == "${pins[$i]}" ]]
  rm -f "$TRIAL/$f"
  cp "$DONOR/$f" "$TRIAL/$f"
done
python3 - "$TRIAL/tools/build.py" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1]); s=p.read_text()
line='    (OUT / "x0x.dis").write_text(dis)'
assert s.count(line)==1
p.write_text(s.replace(line,'    # Private fit trial: leave all verifier input intact, skip unused file.'))
PY
# Replace only our prior rejected private source with the reviewed alternative.
f=firmware/src/dsp/s1c/s1c.c
rm -f "$TRIAL/$f"
patch -s "$BASE/$f" -o "$TRIAL/$f" < "$O/plain02-env-xip.patch"
source "$R/env"
D=$BASE/docs/engineering-delivery/synth-one-realtime-handoff/guarded-dsp
SETTINGS=$D/realtime-playback/direct-settings.json
[[ "$(sha256sum "$FLAGS_BASE" | cut -d' ' -f1)" == 430d2d6d12f91b12a6b88e901550d5854b1c6cf5d9aff72ab9b0fbf68cdbbbeb ]]
[[ "$(sha256sum "$SETTINGS" | cut -d' ' -f1)" == f1751d7d654b7de4a36a4050d85c5379ea0b83615799b8d801a773a1f0a61060 ]]
[[ "$(cat "$R/src/.git/worktrees/attacksub/HEAD")" == d49d780c24c5f74bcf10a4ff6120127f994a7224 ]]
FLAGS="$O/native-plain02-fixed64.flags"
cp "$FLAGS_BASE" "$FLAGS"
printf '%s\n' '-DDNBOX_DIAG_S1_PLAIN02=1' '-DDNBOX_DIAG_S1_PLAIN02_ENV_XIP=1' >> "$FLAGS"
export TMPDIR="$O/tmp" PYTHONDONTWRITEBYTECODE=1 X0X_GEN_CACHE=0 JIELI_DOCKER=0
export X0X_S1C=1 X0X_SYNTHONE_PATCH=1 X0X_FITTAB_IN_APP=1 X0X_FITTAB_RODATA=1 X0X_DEV_PADCAL=0
export DNBOX_DIAG_CHICAGO_TABLE_FIXED64=1
unset DNBOX_PLAIN02_REPRO_EXACT_OPT_OUT
cd "$TRIAL"
python3 -B "$D/build-diagnostic.py" pro --profile nightly-direct-pro \
  --flags "$FLAGS" --settings "$SETTINGS" --nightly-version 0.0.31 |& tee "$O/native-plain02-fixed64-link.log"
out="$TRIAL/build/nightly-direct-pro/smk37"
for f in app.ld gen/p_a.h gen/p_e.h; do cmp "$out/$f" "$base/$f"; done
python3 -B "$R/inlinepair-proof/audit-inline.py" "$out/x0x.elf" "$JIELI_TOOLCHAIN/common/bin/objdump" \
 "$R/emu/target/release/fm1-emu" --nightly-direct | tee "$O/native-plain02-fixed64.layout"
"$DNBOX_NM" -nS "$out/x0x.elf" | awk '$NF ~ /^(osc_pair_plain02|voice_run_generic|voice_generic_env_.*|_s1_hot_load_end|_delay_lease_load_end|_delay_ring_start|_delay_ring_end|_pool_end|_etext)$/' \
 | tee "$O/native-plain02-fixed64.symbols"
sha256sum "$out/x0x.elf" "$out/x0x.bin" "$out/../x0x-smk37.fwsc"
