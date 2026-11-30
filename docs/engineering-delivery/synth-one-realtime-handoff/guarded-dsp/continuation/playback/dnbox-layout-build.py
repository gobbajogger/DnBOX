import os
from pathlib import Path
import runpy
import sys

root = Path.cwd()
sys.path.insert(0, str(root))
from tools import build

script = Path(sys.argv.pop(1)).resolve()
order = Path(sys.argv.pop(1)).read_text().split()
run_tc = build.tc

def tc(tool, *args):
    if tool == "pi32v2/bin/ld" and "_start" in args and "-plugin" in args:
        i = args.index("-T") + 1
        destination = Path(args[-1]).with_name("ordered-app.ld")
        layout = Path(args[i]).read_text()
        marker = "        *(.text*) *(.rodata*)"
        assert layout.count(marker) == 1
        ordered = "".join(f"        *({section})\n" for section in order)
        destination.write_text(layout.replace(marker, ordered + marker))
        args = (*args[:i], destination, *args[i+1:])
    return run_tc(tool, *args)

build.tc = tc
sys.argv[0] = str(script)
runpy.run_path(str(script), run_name="__main__")
