#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
set -eu
cd "$(dirname "$0")/../.."
OUT=${SMC_UI_OUT:-build/host/actual-clip-grid}
mkdir -p "$OUT"
python3 - "$OUT" <<'PY'
import pathlib,sys,hashlib,json
out=pathlib.Path(sys.argv[1]);p=pathlib.Path('firmware/src/app/main_fm1.c');s=p.read_text()
start='#define SMK_CLIP_BAND_ROWS 69u'
end='/* Called from the USB interrupt (usb_poll, 2 kHz).'
assert s.count(start)==s.count(end)==1
body=s[s.index(start):s.index(end)];(out/'actual_clip_grid.inc').write_text(body)
(out/'actual-source.json').write_text(json.dumps({'sourcePath':str(p),'sourceSHA256':hashlib.sha256(p.read_bytes()).hexdigest(),'functionSHA256':hashlib.sha256(body.encode()).hexdigest(),'method':'Unchanged Clip Grid painter and LCD routing extraction; supplied fixture globals; no device I/O'},indent=2)+'\n')
PY
SMC_UI_OUT="$OUT" SMC_UI_TEST_FILE=tests/host/ui_clip_grid_render_test.c sh tests/host/smc_ui_test.sh
