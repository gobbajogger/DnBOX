#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
# DNR3 Remote protocol (REMOTE-FW-PROTOCOL v3.0 section 8, items 1-15) on the whole app (host build),
# the device wiring (editor.c dispatch, usb.c reply hook, x0x.c frame buffer), and mutants that must fail.
#   X0X_REMOTE_MUTANTS=0 skips the mutant builds (each is a whole-app compile).
set -eu
cd "$(dirname "$0")/../.."
. tests/host/original_build.sh
OUT=${X0X_REMOTE_TEST_OUT:-build/host/remote-dnr3}
mkdir -p "$OUT"; OUT=$(cd "$OUT" && pwd)
[ -f build/gen/x0x_drum_tables.h ] || sh host/build_host.sh --generate-only >"$OUT/assets.log" 2>&1
# [2] [15] device wiring: DNR3 frames go to remote_dnr3_frame before the FL header check and only a
# handled frame (0) is consumed; replies never wait (usb.c); the device frame buffer is the editor's.
python3 - <<'PY'
import re, sys
ed = open('firmware/src/app/editor.c').read()
svc = ed[ed.index('static int ed_service(void)'):]
svc = svc[:svc.index('\n}\n')]
i = svc.find('if (!remote_dnr3_frame(p, n)) {')
j = svc.find('p[0] != ED_HDR0')
bad = []
if i < 0 or j < 0 or i > j: bad.append('editor.c: ed_service must offer a frame to remote_dnr3_frame before the FL check and consume it only on 0')
if 'remote_dnr3_tick(plat_ms())' not in svc: bad.append('editor.c: ed_service must call remote_dnr3_tick')
usb = open('firmware/src/usb.c').read()
m = re.search(r'int remote_dnr3_out\(const uint8_t \*frame, uint32_t n\)\n\{(.*?)\n\}', usb, re.S)
if not m or 'remote_dnr3_usb_room(n) && ota_wire_send' not in m.group(1):
    bad.append('usb.c: DNR3 must check room for a complete frame before using the SysEx send path')
x = open('firmware/src/x0x.c').read()
if '#define REMOTE_DNR3_OUTBUF ed_out' not in x: bad.append('x0x.c: the device builds DNR3 frames in ed_out')
src = open('firmware/src/app/remote_dnr3.c').read()
for w in ('X0X_POOL', 'psram', 'PSRAM', 'malloc'):
    if w in src: bad.append('remote_dnr3.c uses ' + w)
for b in bad: print('  FAIL', b)
sys.exit(1 if bad else 0)
PY
build() {   # build <exe> [extra cc args]
    exe=$1; shift
    ${CC:-cc} ${SAN_FLAGS:-} -O1 -g -std=gnu99 -w -DX0X_HOST -DBOARD_SMK37=1 \
        -Ifirmware/src -Ifirmware/src/dsp -Ibuild/gen $ORIGINAL_FLAGS "$@" \
        tests/host/remote_dnr3_test.c $ORIGINAL_SOURCES -lm -o "$exe"
}
build "$OUT/test"
"$OUT/test"
[ "${X0X_REMOTE_MUTANTS:-1}" = 0 ] && exit 0
# Mutants: each breaks one rule of the spec; the test must fail on every one.
python3 - "$OUT" <<'PY'
import sys
out = sys.argv[1]
src = open('firmware/src/app/remote_dnr3.c').read()
muts = {
  'nocrc':  ('if (len != n - 14u || crc != rd_g(p + n - 5u, 5))', 'if (len != n - 14u)'),
  'norev':  ('rd.dirty = 0, rd.rev = (rd.rev + 1u) & 0x0FFFFFFFu;', 'rd.dirty = 0;'),
  'nocache':('if (f & 0x80u && rd.clen &&', 'if (0 && rd.clen &&'),
  'nolease':('st = !rd.active ? RS_DENIED :', 'st = 0 ? RS_DENIED :'),
}
for k, (a, b) in muts.items():
    assert src.count(a) == 1, k
    open(f'{out}/mut_{k}.c', 'w').write(src.replace(a, b).replace('#include "remote_dnr3.h"', '#include "app/remote_dnr3.h"').replace('#include "../crc32_nibble.h"', '#include "crc32_nibble.h"').replace('#include "version.h"', '#include "app/version.h"'))
PY
rc=0
for m in nocrc norev nocache nolease; do
    build "$OUT/mut_$m" "-DREMOTE_DNR3_SOURCE=\"$OUT/mut_$m.c\""
    if "$OUT/mut_$m" >"$OUT/mut_$m.log" 2>&1; then
        echo "  FAIL mutant $m survived (the test did not notice)"; rc=1
    else
        echo "  mutant $m killed"
    fi
done
exit $rc
