"""Reproduce the single-operand flash-dispatch control for the archived Elite link."""
import argparse
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("source", type=Path)
parser.add_argument("build_directory", type=Path)
parser.add_argument("destination", type=Path)
args = parser.parse_args()
source = args.source.resolve()
build_directory = args.build_directory.resolve()
destination = args.destination.resolve()
sys.path.insert(0, str(source / "tools"))
import add_ctl
import fm1pkg_make as package

package.set_board("smk37")
package.SDK = Path(os.environ["AC79_SDK"])
elf = build_directory / "x0x.elf"
symbols = {}
for line in subprocess.check_output(["nm", "-S", elf], text=True).splitlines():
    fields = line.split()
    if len(fields) in (3, 4):
        symbols[fields[-1]] = int(fields[0], 16)
load = symbols["_s1_hot_load"]
start = symbols["_s1_hot_start"]
operand = struct.pack("<H I H I H", 0xffc1, load, 0xffc3, start, 0x1e3d)
def replace_ram_target(data):
    if data.count(operand) != 1:
        raise ValueError("expected a unique pair of address loads and subtraction")
    at = data.index(operand) + 8
    return data[:at] + struct.pack("<I", load) + data[at + 4:]

original = (build_directory / "x0x.bin").read_bytes()
package_name = "x0x-smk37-elite.fwsc"
stock_package = (build_directory.parent / package_name).read_bytes()
identity = add_ctl.logical_of(stock_package)[0]
ota = (build_directory / "loader/ota.bin").read_bytes()
regions = {k: (build_directory / (k + ".img")).read_bytes() for k in ("xdata", "fdata", "fittab")}
def wrap(image):
    return package.ufw(package.flash_image(image, package.KEY), ota, identity, **regions)

guard_pc = original.index(operand) + 0x02000120
if not symbols["fm1_guard_enable"] <= guard_pc < symbols["fm1_guard_enable"] + 0x124:
    raise ValueError("the operand is outside the expected guard routine")
if wrap(original) != stock_package:
    raise ValueError("source diagnostic package did not reproduce byte for byte")
control = replace_ram_target(original)
destination.mkdir()
(destination / "x0x.elf").write_bytes(replace_ram_target(elf.read_bytes()))
(destination / "x0x.bin").write_bytes(control)
(destination / package_name).write_bytes(wrap(control))
for name in regions:
    shutil.copy2(build_directory / (name + ".img"), destination)
print(json.dumps({"changed_app_offsets": [i for i,(a,b) in enumerate(zip(original, control)) if a != b]}))
