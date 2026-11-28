#!/usr/bin/env bash
set -euo pipefail
# Apply after the baseline proof's patches, before the model build.
here="$(cd "$(dirname "$0")" && pwd)"
case "${1:?candidate, instrumented, or control}" in
  candidate) git apply "$here/log-floor.patch";;
  instrumented) python3 "$here/instrument.py";;
  control) ;;
  *) exit 2;;
esac
if [[ "${2:-stock}" == wet ]]; then
  python3 - "$here/../../wet-fixture.patch" <<'PY'
from pathlib import Path
import sys
p=Path('firmware/src/dsp/s1c/s1c.c');s=p.read_text()
w=Path(sys.argv[1]).read_text()
add='\n'.join(x[1:] for x in w.splitlines() if x.startswith('+') and not x.startswith('+++'))
k='void s1c_render(s1c *s, float *outl, float *outr, unsigned n)\n{\n    unsigned f, i;\n'
assert s.count(k)==1
p.write_text(s.replace(k,k+add+'\n'))
PY
fi
