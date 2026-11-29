"""Audit the native prepared voice island and both controller/fallback address layouts."""
from pathlib import Path
import os
import re
import subprocess
import sys
from audit_control import approved_calls

OBJDUMP = str(Path(os.environ["JIELI_TOOLCHAIN"]) / "common/bin/objdump")
EMU = os.environ["FM1_EMULATOR_DECODER"]
elf = Path(sys.argv[1])
symbols = {}
for row in subprocess.check_output(["nm", "-n", "-S", elf], text=True, stderr=subprocess.DEVNULL).splitlines():
    addr, *fields = row.split()
    if len(fields) in (2, 3):
        symbols[fields[-1]] = int(addr, 16)

ranges = ("_s1_hot_load", "_s1_hot_load_end", "_s1_hot_start", "_s1_hot_limit", "_s1_hot_controller_end")
assert all(name in symbols for name in ranges), "missing guarded prepared-voice ranges"
load, end, start, limit, controller_end = (symbols[name] for name in ranges)
assert 0x02000120 <= load < end <= symbols["_etext"]
assert controller_end == 0x01C07EE0 < start == 0x01C08000 < limit <= symbols["_data_start"]
assert start + (end - load) <= limit
assert 0x01C20000 <= symbols["_pool_start"] <= symbols["_pool_end"] <= 0x01C71E00
assert symbols["_guard0"] == symbols["_xpool_end"] == 0x01C77600
assert symbols["_guard1"] == 0x01C7A000
assert symbols["_crt_status"] == limit < symbols["_data_start"] < symbols["_bss_end"] <= symbols["_pool_start"]
closure = {"voice_run_prepared", "s1u_env_step", "s1u_ladder_a", "fm_expf", "fm_exp2_nf", "fm_floorf"}
assert all(load <= symbols[name] < end for name in closure)

dis = subprocess.check_output(
    [OBJDUMP, "-d", "--mcpu=r3", f"--start-address={load:#x}", f"--stop-address={end:#x}", elf], text=True
)
op = re.compile(r"^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2} +)+)\s*(.*)$")
target = re.compile(r":\s*([0-9a-f]+)\s*>")
rows = dis.splitlines()
inputs = []
decoded_control = set()
absolute_control = approved_calls(elf, OBJDUMP, EMU)
seen_absolute = set()
for i, line in enumerate(rows):
    match = op.match(line)
    if not match:
        continue
    addr, raw, instruction = int(match[1], 16), match[2], match[3]
    if not load <= addr < end:
        continue
    inputs.append(f"{addr:x}: {raw}")
    if "<unknown instruction>" in instruction:
        raise AssertionError(f"undecoded island instruction: {line.strip()}")
    if addr in absolute_control:
        assert re.search(r"\b(?:call|goto) r\d+\b", instruction), line
        seen_absolute.add(addr)
        continue
    if re.search(r"\b(?:call|goto)\b", instruction):
        branch = target.search(instruction)
        if not branch and i + 1 < len(rows) and not op.match(rows[i + 1]):
            branch = target.search(rows[i + 1])
        assert branch and load <= int(branch[1], 16) < end, line
        decoded_control.add(addr)

micro_ops = subprocess.check_output([EMU, "--describe", "/dev/stdin"], input="\n".join(inputs) + "\n", text=True)
native_branches = set()
for line in micro_ops.splitlines():
    pc, meaning = line.split("|", 1)
    if meaning.startswith("T "):
        assert load <= int(meaning[2:], 16) < end, line
        native_branches.add(int(pc, 16))
    elif meaning.startswith("I "):
        value = int(meaning.split()[-1])
        assert not load <= value < end, f"absolute reference into relocated island: {line}"
assert seen_absolute == set(absolute_control), "approved register control site missing from island disassembly"
assert not seen_absolute & native_branches, "register controls appeared in strict relative branch set"
assert native_branches == decoded_control, "native decoders disagreed about the island's direct control transfers"
print(f"guarded code and its dependencies use {end-load} bytes of a {limit-start}-byte SRAM extent")
print(f"FPU-aware objdump checked {len(decoded_control)} controls, strict decoder checked {len(native_branches)}")
for pc, approved in sorted(absolute_control.items()):
    for caller, name, address, origin in approved:
        print(f"absolute XIP edge {caller} at {pc:#010x} to {name} at {address:#010x}, from {origin:#010x}")
print(f"remaining pool margin above the 8 KiB reserve is {0x01C72000-symbols['_pool_end']} B")
for name in sorted(closure):
    print(f"{name:>20} source {symbols[name]:#010x}  SRAM {start+symbols[name]-load:#010x}")
