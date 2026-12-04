#!/usr/bin/env python3
"""Manually audit native S1 idle calls after linking; no device access.

Usage: python3 tests/host/s1c_idle_native_audit.py x0x.elf \
           --toolchain /path/to/jieli-linux-toolchains-20260730.1

The two copied islands share a relocation delta. Relative calls/gotos from
either island must stay in their combined load range. The history helper may
remain in XIP only when eligibility checks and conditional normalization use
its original absolute address. Silent advancement must not call it again.
This checks every decoded direct transfer in these three functions, not the
entire firmware call graph. Other register calls are reported for review; their
runtime relocation values are outside this static audit's scope.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys


ROOTS = ("silent_eligible", "silent_advance", "silent_history")
HISTORY_CALLS = {"silent_eligible": 2, "silent_advance": 0}
OP = re.compile(r"^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+)+)\s*(.*)$")
DIRECT = re.compile(r"\b(call|goto)\s+(-?\d+)\b")
INDIRECT = re.compile(r"\b(call|goto)\s+(r\d+)\b")
ANNOTATION = re.compile(r":\s*([0-9a-f]+)\s*>")


def tool(root, name):
    candidates = [root / "common/bin" / name, root / "pi32v2/bin" / name]
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    raise ValueError(f"missing tool {name} below {root}")


def read_symbols(nm, elf):
    result = {}
    for row in subprocess.check_output([nm, "-n", "-S", str(elf)], text=True).splitlines():
        fields = row.split()
        if len(fields) not in (3, 4) or not re.fullmatch(r"[0-9a-fA-F]+", fields[0]):
            continue
        result[fields[-1]] = (int(fields[0], 16), int(fields[1], 16) if len(fields) == 4 else 0)
    return result


def absolute_entry(rows, index, register):
    """Recognize an unchanged immediate entry in the same straight-line block."""
    for _, _, instruction in reversed(rows[:index]):
        if re.search(r"\b(?:call|goto)\b", instruction):
            return None
        # A paired-register load or any other write also invalidates the value.
        lhs = instruction.split("=", 1)[0]
        if re.search(rf"(?<![a-z0-9]){register}(?!\d)", lhs) and ("=" in instruction or "++" in instruction):
            match = re.fullmatch(
                rf"{register}\s*=\s*(-?(?:0x[0-9a-f]+|\d+))(?:\s+<[^>]*>)?(?:\s+#)?", instruction)
            return int(match[1], 0) if match else None
    return None


def audit(elf, toolchain):
    symbols = read_symbols(tool(toolchain, "nm"), elf)
    required = (*ROOTS, "_s1_hot_load", "_s1_hot_load_end", "_s1_hot_start",
                "_s1_hot_limit", "_delay_lease_load_end", "_delay_lease_exec_end", "_etext")
    missing = [name for name in required if name not in symbols]
    if missing:
        raise ValueError("missing symbols: " + ", ".join(missing))
    address = lambda name: symbols[name][0]
    load, hot_end, lease_end = map(address, ("_s1_hot_load", "_s1_hot_load_end", "_delay_lease_load_end"))
    start, limit, exec_end = map(address, ("_s1_hot_start", "_s1_hot_limit", "_delay_lease_exec_end"))
    delta = start - load
    if not (load < hot_end < lease_end <= address("_etext") and
            limit - hot_end == delta and exec_end - lease_end == delta):
        raise ValueError("copied islands do not have the expected common relocation delta")
    for name in ROOTS[:2]:
        begin, size = symbols[name]
        if not (hot_end <= begin < begin + size <= lease_end):
            raise ValueError(f"{name} is not fully inside the copied render lease")

    disassembly = subprocess.check_output([
        tool(toolchain, "objdump"), "-d", "--mcpu=r3",
        f"--start-address={min(address(name) for name in ROOTS):#x}",
        f"--stop-address={max(sum(symbols[name]) for name in ROOTS):#x}", str(elf)
    ], text=True)
    decoded = []
    for line in disassembly.splitlines():
        match = OP.match(line)
        if match:
            decoded.append((int(match[1], 16), bytes.fromhex(match[2]), match[3].strip()))
        elif decoded and ANNOTATION.search(line):
            pc, raw, instruction = decoded[-1]
            decoded[-1] = (pc, raw, instruction + " " + line.strip())

    report = {
        "elf": elf.name, "elf_sha256": hashlib.sha256(elf.read_bytes()).hexdigest(),
        "copied_load_range": [hex(load), hex(lease_end)],
        "copied_exec_range": [hex(start), hex(exec_end)], "relocation_delta": delta,
        "functions": {}, "relative_calls": [], "absolute_history_calls": [],
        "other_register_calls": [], "errors": [],
        "scope": "All direct calls/gotos in three idle functions; explicit absolute history entries. Other register calls are reported, not resolved."
    }
    helper = address("silent_history")
    helper_copied = load <= helper < lease_end
    for name in ROOTS:
        begin, size = symbols[name]
        rows = [row for row in decoded if begin <= row[0] < begin + size]
        cursor, direct_count, helper_calls = begin, 0, 0
        for index, (pc, raw, instruction) in enumerate(rows):
            if pc != cursor or "<unknown instruction>" in instruction:
                raise ValueError(f"incomplete r3 decoding at {name}:{pc:#x}")
            cursor = pc + len(raw)
            direct, indirect = DIRECT.search(instruction), INDIRECT.search(instruction)
            if direct:
                target = cursor + int(direct[2])
                annotation = ANNOTATION.search(instruction)
                if annotation and int(annotation[1], 16) != target:
                    raise ValueError(f"inconsistent branch target at {pc:#x}: {instruction}")
                direct_count += 1
                if load <= pc < lease_end and not load <= target < lease_end:
                    report["errors"].append(
                        f"{name} relative {direct[1]} at {pc:#010x} leaves copied code for {target:#010x}; "
                        f"relocated target {target + delta:#010x}, return {cursor + delta:#010x}")
                if direct[1] == "call":
                    target_names = sorted(n for n, (a, z) in symbols.items() if a == target and z)
                    report["relative_calls"].append({"function": name, "pc": hex(pc),
                                                     "target": hex(target), "symbols": target_names})
                    if target == helper:
                        helper_calls += 1
            elif indirect:
                target = absolute_entry(rows, index, indirect[2])
                entry = {"function": name, "pc": hex(pc), "instruction": instruction}
                if target == helper and not helper_copied:
                    helper_calls += 1
                    entry["target"] = hex(target)
                    report["absolute_history_calls"].append(entry)
                else:
                    report["other_register_calls"].append(entry)
            elif re.search(r"\b(?:call|goto)\b", instruction):
                raise ValueError(f"unrecognized control transfer at {pc:#x}: {instruction}")
        if cursor != begin + size:
            raise ValueError(f"incomplete function decoding: {name}")
        if name in HISTORY_CALLS and helper_calls != HISTORY_CALLS[name]:
            report["errors"].append(
                f"{name}: expected {HISTORY_CALLS[name]} verified calls to silent_history, found {helper_calls}"
            )
        report["functions"][name] = {"address": hex(begin), "size": size,
                                      "instructions": len(rows), "direct_transfers": direct_count}
    report["result"] = "FAIL" if report["errors"] else "PASS"
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("elf", type=Path)
    parser.add_argument("--toolchain", type=Path, default=os.environ.get("JIELI_TOOLCHAIN"))
    parser.add_argument("--json", type=Path, help="write a compact machine-readable receipt")
    args = parser.parse_args()
    if args.toolchain is None:
        parser.error("supply --toolchain or JIELI_TOOLCHAIN")
    try:
        report = audit(args.elf, args.toolchain)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"s1c idle native audit FAIL: {error}", file=sys.stderr)
        return 2
    if args.json:
        args.json.write_text(json.dumps(report, indent=2) + "\n")
    print(f"s1c idle native audit {report['result']} elf_sha256={report['elf_sha256']}")
    for name, result in report["functions"].items():
        print(f"  {name}: {result['instructions']} instructions, {result['direct_transfers']} direct transfers")
    print(f"  {len(report['absolute_history_calls'])} explicit absolute history calls; "
          f"{len(report['other_register_calls'])} other register calls reported for review")
    for error in report["errors"]:
        print(f"  ERROR: {error}")
    return 0 if report["result"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
