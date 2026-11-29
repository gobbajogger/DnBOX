#!/usr/bin/env bash
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
O=$(realpath "${1:?directory with unmodified native Pro replay}")
EMU=$(realpath "${2:?pinned strict emulator}")
D=$(cd "$HERE/.." && pwd)
for v in room-only delay-only neither; do
 python3 "$HERE/wet-factor.py" "$O" "$EMU" "$v"
 python3 - "$D/full-receipt.py" "$O/pro.elf" "$O/layout.s" "$O/$v" "$v" <<'PY' >"$O/$v/receipt.json"
import sys
from pathlib import Path
src=Path(sys.argv.pop(1)); v=sys.argv.pop()
r,d={'room-only':(True,False),'delay-only':(False,True),'neither':(False,False)}[v]
original="assert t['RVON']>0 and t['RVMIX']>0 and t['DLON']>0 and t['DLMIX']>0,t"
check=f"assert (t['RVON']>0)=={r} and (t['DLON']>0)=={d} and abs(t['RVMIX']-.5)<1e-6 and abs(t['DLMIX']-.3625)<1e-6,t"
code=src.read_text(); assert code.count(original)==1
exec(compile(code.replace(original,check),str(src),'exec'))
PY
done
