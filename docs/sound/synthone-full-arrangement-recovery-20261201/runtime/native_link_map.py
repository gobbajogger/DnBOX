"""Observe the existing native build commands and request an application map."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
import threading

map_path = Path(sys.argv[1]).resolve()
commands_path = map_path.with_suffix(".commands.jsonl")
build_script = sys.argv[2]
sys.argv = sys.argv[2:]
ordinary_run = subprocess.run
lock = threading.Lock()


def mapped_run(command, *args, **kwargs):
    if isinstance(command, (list, tuple)):
        command = [str(value) for value in command]
        if command[0].endswith("/pi32v2/bin/ld") and "-o" in command:
            output = command[command.index("-o") + 1]
            if output.endswith("/x0x.elf"):
                command = [*command, "-Map", str(map_path)]
                map_path.with_suffix(".argv.json").write_text(
                    json.dumps(command, indent=2) + "\n"
                )
        with lock, commands_path.open("a") as stream:
            stream.write(json.dumps({"command": command,
                                     "cwd": str(kwargs.get("cwd", Path.cwd()))}) + "\n")
    return ordinary_run(command, *args, **kwargs)


subprocess.run = mapped_run
runpy.run_path(build_script, run_name="__main__")
