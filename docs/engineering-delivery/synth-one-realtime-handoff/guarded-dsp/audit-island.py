"""Check the protected code's entry points, static references and memory boundaries."""
import argparse
import os
from pathlib import Path
import re
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("elf", type=Path)
parser.add_argument("variant", choices=("small", "stock909", "big", "wide"))
args = parser.parse_args()
symbols = {}
for row in subprocess.check_output(["nm", "-S", args.elf], text=True).splitlines():
    fields = row.split()
    if len(fields) in (3, 4):
        symbols[fields[-1]] = (int(fields[0], 16), int(fields[1], 16) if len(fields) == 4 else 0)

def address(name):
    return symbols[name][0]

start, end, ram, limit = map(address, ("_s1_hot_load", "_s1_hot_load_end", "_s1_hot_start", "_s1_hot_limit"))
roots = ["voice_run_prepared", "voice_run_prepared_edge", "s1u_comp_st"]
if args.variant in ("small", "stock909"):
    roots.extend(["bank_block", "cy_body", "cy_sustain", "cp_run", "cb_run"])
else:
    roots.extend(["s1u_lfo_tick", "s1u_comp", "d8_render", "d9_render", "fx_reverb", "master_process_st"])
if args.variant == "wide":
    roots.extend(["s1c_render", "split_upper", "bass_claim_peer"])
if args.variant == "stock909":
    roots.append("d9_render")
for name in roots:
    pc, size = symbols[name]
    assert size and start <= pc < pc + size <= end, (name, pc, size)
assert limit == address("_crt_status") <= address("_data_start")
assert address("_bss_end") <= address("_pool_start") < address("_pool_end") <= 0x01c71e00
assert address("_guard0") == address("_xpool_end") == 0x01c77600
objdump = Path(os.environ["JIELI_TOOLCHAIN"]) / "common/bin/objdump"
disassembly = subprocess.check_output([objdump, "-d", "--mcpu=r3", f"--start-address={start:#x}",
                                       f"--stop-address={end:#x}", args.elf], text=True)
indirect = re.compile(r"\b(?:tbb|tbh|tbw|tbd|call r\d+|goto r\d+)\b")
address_load = re.compile(r"\br\d+ = (?:0x[\dA-Fa-f]+|\d+) *<")
target_address = re.compile(r":\s*([\da-f]+)\s*>")
for line in disassembly.splitlines():
    if indirect.search(line):
        raise ValueError("unresolved indirect transfer: " + line)
    if address_load.search(line) and (target := target_address.search(line)):
        assert not start <= int(target[1], 16) < end, line
print(f"{end-start} code bytes in {limit-ram} permanently protected bytes")
for name in roots:
    pc = address(name)
    print(f"{name} flash {pc:#010x} SRAM {ram+pc-start:#010x}")
