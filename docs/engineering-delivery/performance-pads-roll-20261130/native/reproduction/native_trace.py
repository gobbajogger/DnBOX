#!/usr/bin/env python3
"""Record actual native commands and request an application linker map."""
import argparse
import datetime
import json
from pathlib import Path
import runpy
import subprocess
import sys
import threading
import time

sys.dont_write_bytecode = True
p = argparse.ArgumentParser(description=__doc__)
p.add_argument("--map", type=Path, required=True)
p.add_argument("--commands", type=Path, required=True)
p.add_argument("script")
p.add_argument("arguments", nargs=argparse.REMAINDER)
a = p.parse_args()
map_path, command_path = a.map.resolve(), a.commands.resolve()
allowed = Path(__file__).resolve().parent
for target in (map_path, command_path):
    if allowed not in target.parents:
        p.error("Map and command record must remain inside this validation directory")
    if target.exists():
        p.error(f"Refusing to overwrite existing evidence: {target}")
command_path.touch(exist_ok=False)
real_run, lock, serial = subprocess.run, threading.Lock(), 0


def emit(row):
    with lock, command_path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(row, sort_keys=True) + "\n")


def traced_run(command, *args, **kwargs):
    global serial
    argv = [str(value) for value in command] if isinstance(command, (list, tuple)) else command
    if isinstance(argv, list) and argv[0].endswith("/pi32v2/bin/ld") and "-o" in argv:
        if argv[argv.index("-o") + 1].endswith("/x0x.elf"):
            argv = [*argv, "-Map", str(map_path)]
    with lock:
        serial += 1
        command_id = serial
    start = time.monotonic()
    emit({"event": "start", "id": command_id, "command": argv,
          "cwd": str(kwargs.get("cwd", Path.cwd())),
          "utc": datetime.datetime.now(datetime.timezone.utc).isoformat()})
    try:
        result = real_run(argv, *args, **kwargs)
    except BaseException as exc:
        emit({"event": "finish", "id": command_id,
              "seconds": round(time.monotonic() - start, 3), "error": str(exc)})
        raise
    emit({"event": "finish", "id": command_id, "exit": result.returncode,
          "seconds": round(time.monotonic() - start, 3)})
    return result


subprocess.run = traced_run
sys.argv = [a.script, *a.arguments]
runpy.run_path(a.script, run_name="__main__")
