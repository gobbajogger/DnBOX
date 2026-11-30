"""Build the full-tail diagnostic for the source and native toolchain in this handoff."""
import argparse
import json
import os
from pathlib import Path
import shlex
import sys

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("model", choices=["elite", "pro"])
parser.add_argument("--profile", help="build directory name used in the ELF symbol strings")
parser.add_argument("--settings", type=Path, default=Path(__file__).with_name("settings.json"))
parser.add_argument("--flags", type=Path, default=Path(__file__).with_name("flags.txt"))
parser.add_argument("--nightly-version", help="Use this version and the checked-out source commit")
args = parser.parse_args()
if not (Path.cwd() / "firmware/app.ld").is_file():
    parser.error("Run this script from the root of the patched firmware checkout")

here = Path(__file__).resolve().parent
os.environ.update(MODEL=args.model, X0X_UI_SMALL_CANVAS="1", X0X_DEV_PADCAL="0")
sys.path.insert(0, str(Path.cwd()))
from tools import build

settings = json.loads(args.settings.read_text())
profile = args.profile or f"{settings['profile_prefix']}-{args.model}"
build.OUT = build.OUT / profile
build.CFLAGS.extend(shlex.split(args.flags.read_text()))
build.CFLAGS.extend([
    "-DX0X_CORE_PLAN=3", "-DDNBOX_S1_SKIP_FIXED=1", "-DDNBOX_S1_LAZY_PEER=1",
    "-DDNBOX_S1_WORK_SPLIT=1", "-DDNBOX_S1_SPLIT_START=2", "-DS1C_SPLIT_SPAN=256u",
])
build.ORIGINAL_SYNTH_O2_UNITS.update(["s1c", "s1u"])
build.ORIGINAL_SYNTH_OZ_UNITS.update(
    Path(unit).stem for unit in (*build.ORIGINAL_SYNTH_UNITS, *build.ORIGINAL_SYNTH_BACKENDS)
    if "miami" in Path(unit).stem
)
build.ORIGINAL_SYNTH_OZ_UNITS.update((here.parent / "fixture/cold-units.txt").read_text().split())
build.ORIGINAL_SYNTH_OZ_UNITS.update(settings.get("additional_cold_units", []))
ordinary_commands = build.app_compile_commands

def compile_units(flags, original_synth, wobble):
    units, objects = ordinary_commands(flags, original_synth, wobble)
    commands = []
    for command in units:
        unit = Path(command[command.index("-c") + 1]).stem
        extra = settings["units"].get(unit, [])
        replaces_opt = any(item in ("-Os", "-Oz", "-O2", "-O3") for item in extra)
        command = [item for item in command if
                   (item != "-flto" or "-fno-lto" not in extra)
                   and (item not in ("-Os", "-Oz", "-O2", "-O3") or not replaces_opt)]
        commands.append([*command, *extra])
    return commands, objects

build.app_compile_commands = compile_units
sys.argv[1:] = ["--board", "smk37", "--model", args.model, "--nightly-version",
                args.nightly_version or "0.0.0"]
if args.nightly_version is None:
    sys.argv[1:] += ["--git-sha", "e00f689dcab38f396dc23325e0f8eef515925489"]
raise SystemExit(build.main())
