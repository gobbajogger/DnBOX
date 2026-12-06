#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
# Production host source closure, release DSP flags, and exact idle-on/off traces.
# Override S1_IDLE_PROFILE for the delivery's recorded native flags.
set -eu
cd "$(dirname "$0")/../.."
python3 - "${1:-build/host/s1c-idle-engine}" <<'PY'
import filecmp
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys

root = Path.cwd()
out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True, exist_ok=True)
profile = Path(os.environ.get("S1_IDLE_PROFILE", str(root /
    "docs/engineering-delivery/synth-one-realtime-handoff/guarded-dsp/realtime-playback/flags.txt")))
# Native framebuffer/input/DMA and flash-bank layout switches have no host
# equivalent. INIT does not need a factory pack; preserve every DSP switch.
native_only = ("-DDNBOX_DIAG_QUEUED_", "-DX0X_CANVAS_TAPE", "-DDNBOX_UI_",
               "-DDNBOX_INPUT_", "-DDNBOX_TIMER5_", "-DDNBOX_DIAG_S1_906_SPLIT=")
profile_flags = shlex.split(profile.read_text())
omitted = [flag for flag in profile_flags if flag.startswith(native_only)]
flags = [flag for flag in profile_flags
         if not flag.startswith((*native_only, "-DDNBOX_S1_SILENT_ADVANCE="))]
flags += ["-DX0X_S1C=1", "-DX0X_CORE_PLAN=3", "-DDNBOX_S1_SKIP_FIXED=1",
          "-DDNBOX_S1_LAZY_PEER=1", "-DDNBOX_S1_WORK_SPLIT=1",
          "-DDNBOX_S1_SPLIT_START=2", "-DS1C_SPLIT_SPAN=256u"]
(out / "profile.json").write_text(json.dumps(
    {"profile": str(profile), "flags": flags, "native_only_omitted": omitted}, indent=2) + "\n")
wrapper = out / "compiler.py"
wrapper.write_text("#!" + sys.executable + "\n" + '''import json,os,shlex,sys
compiler = shlex.split(os.environ["S1_IDLE_CC"])
args = ["tests/host/s1c_idle_engine_test.c" if arg == "host/x0x_host.c" else arg
        for arg in sys.argv[1:]]
command = compiler + args + ["-Wl,--wrap=s1_part_render", "-Wl,--wrap=s1_part_note"]
with open(os.environ["S1_IDLE_COMMAND"], "w") as output:
    json.dump(command, output, indent=2)
os.execvp(compiler[0], command)
''')
wrapper.chmod(0o755)
for name, enabled in (("reference", 0), ("candidate", 1)):
    env = dict(os.environ, CC=str(wrapper), S1_IDLE_CC=os.environ.get("CC", "cc"),
               S1_IDLE_COMMAND=str(out / (name + "-command.json")),
               X0X_HOST_OUT=str(out / name), X0X_S1C="1", X0X_SYNTHONE_PATCH="1",
               X0X_DEV_WOBBLE="0", X0X_SUPERJ6_FACTORY="0",
               X0X_HOST_DEFS=" ".join(flags + [f"-DDNBOX_DIAG_MEASURED_JOB_MIX={enabled}"]))
    with (out / (name + "-build.log")).open("w") as log:
        subprocess.run(["sh", "host/build_host.sh"], cwd=root, env=env,
                       stdout=log, stderr=subprocess.STDOUT, check=True)
    with (out / (name + "-run.log")).open("w") as log:
        subprocess.run([str(out / name), str(out / (name + ".bin"))], cwd=root,
                       stdout=log, stderr=subprocess.STDOUT, check=True)
    print(f"{name}: whole-engine assertions PASS", flush=True)
reference, candidate = (out / (name + ".bin") for name in ("reference", "candidate"))
if not filecmp.cmp(reference, candidate, shallow=False):
    a, b = reference.read_bytes(), candidate.read_bytes()
    first = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    raise SystemExit(f"FAIL idle-on/off trace mismatch at byte {first}; traces and checkpoints: {out}")
result = {"status": "PASS", "bytes": candidate.stat().st_size,
          "sha256": hashlib.sha256(candidate.read_bytes()).hexdigest(),
          "coverage": ["both production owners", "cold idle and queued wake",
                       "damper and release", "effect tails without voices",
                       "arp idle, held rests, exact event frames and restart"],
          "target_cpu": "NOT_RUN; host functional regression only"}
(out / "result.json").write_text(json.dumps(result, indent=2) + "\n")
print("PASS Synth One idle-on/off audio, event, meter and DSP traces are bit-identical")
print(json.dumps(result))
PY
