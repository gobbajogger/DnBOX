#!/usr/bin/env python3
"""Audit PI32 dispatch transfers and Synth One wheel XIP wrappers; no device access.

Example:
  python3 tests/host/synthone_mod_native_audit.py path/to/x0x.elf \
    --toolchain /path/to/jieli-toolchain --source-root /path/to/firmware-repo \
    --json path/to/native-dispatch.json

The r3 decoder and byte-span checks derive from s1c_idle_native_audit.py.
Every decoded direct call/goto in the selected functions must stay in the
combined copied load image. No fixed instruction width or idle-specific call
count is assumed. Linker-labelled switch tables are data, not instructions.
Register/table transfers are reported separately; only immediate register
entries in the same straight-line block are resolved. A PASS therefore proves
the stated direct-transfer/source-wrapper scope, not the entire firmware call
graph, dynamic register targets, switch-index bounds, or hardware timing.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys


REQUIRED = ("drain", "midi_in", "apply_param", "apply_base", "s1_patch_boundary")
HELPERS = ("mod_apply", "live_rec_legato", "live_rec_accept", "brk_preview_interrupt",
           "original_sound_bend_id")
BOUNDARIES = ("_s1_hot_load", "_s1_hot_load_end", "_s1_hot_start", "_s1_hot_limit",
              "_delay_lease_load_end", "_delay_lease_exec_end", "_etext")
SOURCE_CALLS = {
    "firmware/src/app/engine.c": {
        "apply_param": ("s1_part_mod", "s1_mod_crush", "s1_mod_takeover"),
        "apply_base": ("s1_part_mod",),
    },
    "firmware/src/app/original_presets.inc": {
        "s1_patch_boundary": ("s1_patch_at", "s1_mod_target", "s1_mod_takeover",
                              "s1_patch_store_extra", "s1_part_mod"),
    },
}
OP = re.compile(r"^\s*([0-9a-fA-F]+):\s+((?:[0-9a-fA-F]{2}\s+)+)\s*(.*)$")
DIRECT = re.compile(r"\b(call|goto)\s+(-?(?:0x[0-9a-fA-F]+|\d+))\b")
INDIRECT = re.compile(r"\b(call|goto)\s+(r\d+)\b")
ANNOTATION = re.compile(r":\s*([0-9a-fA-F]+)\s*>")
TABLE = re.compile(r"\b(tb[bh])\s+\[([^]]+)\]")


def tool(root, name):
    for candidate in (root / "common/bin" / name, root / "pi32v2/bin" / name):
        if candidate.is_file():
            return str(candidate)
    raise ValueError(f"missing tool {name} below {root}")


def read_symbols(nm, elf):
    result = {}
    for line in subprocess.check_output([nm, "-n", "-S", str(elf)], text=True).splitlines():
        fields = line.split()
        if len(fields) in (3, 4) and re.fullmatch(r"[0-9a-fA-F]+", fields[0]):
            result[fields[-1]] = (int(fields[0], 16), int(fields[1], 16) if len(fields) == 4 else 0)
    return result


def select_functions(symbols):
    missing = [name for name in REQUIRED if name not in symbols or not symbols[name][1]]
    if missing:
        raise ValueError("missing required functions: " + ", ".join(missing))
    families = REQUIRED + HELPERS
    return sorted((name for name, (_, size) in symbols.items() if size and
                   any(name == base or name.startswith(base + ".") for base in families)),
                  key=lambda name: (symbols[name][0], name))


def table_ranges(symbols):
    result = []
    for name, (begin, _) in symbols.items():
        if name.startswith(".GJTIS"):
            end_name = ".GJTIE" + name[len(".GJTIS"):]
            if end_name not in symbols or symbols[end_name][0] <= begin:
                raise ValueError(f"missing/invalid end of switch table {name}")
            result.append((begin, symbols[end_name][0], name))
    return result


def decode(disassembly):
    rows = []
    for line in disassembly.splitlines():
        match = OP.match(line)
        if match:
            rows.append((int(match[1], 16), bytes.fromhex(match[2]), match[3].strip()))
        elif rows and ANNOTATION.search(line):
            pc, raw, instruction = rows[-1]
            rows[-1] = (pc, raw, instruction + " " + line.strip())
    return rows


def absolute_entry(rows, index, register):
    """Resolve only an unmodified immediate entry since the last transfer."""
    for _, _, instruction in reversed(rows[:index]):
        if re.search(r"\b(?:call|goto|tb[bh])\b", instruction):
            return None
        lhs = instruction.split("=", 1)[0]
        if re.search(rf"(?<![a-z0-9]){register}(?!\d)", lhs) and ("=" in instruction or "++" in instruction):
            match = re.fullmatch(rf"{register}\s*=\s*(-?(?:0x[0-9a-fA-F]+|\d+))"
                                 r"(?:\s*<[^>]*>)?(?:\s*#)?", instruction)
            return int(match[1], 16 if "x" in match[1].lower() else 10) if match else None
    return None


def inspect_function(name, begin, size, rows, symbols, load, lease_end, tables):
    rows = [row for row in rows if begin <= row[0] < begin + size]
    result = {"address": hex(begin), "size": size, "instructions": 0, "data_bytes": 0,
              "direct_transfers": [], "absolute_register_transfers": [],
              "unresolved_register_transfers": [], "table_transfers": [], "errors": []}
    cursor = begin
    for index, (pc, raw, instruction) in enumerate(rows):
        if pc != cursor or not raw or pc + len(raw) > begin + size:
            raise ValueError(f"incomplete r3 decoding at {name}:{pc:#x} (expected {cursor:#x})")
        cursor = pc + len(raw)
        data = next((t for t in tables if t[0] <= pc < t[1]), None)
        if data:
            if cursor > data[1]:
                raise ValueError(f"decoder row crosses switch table end at {name}:{pc:#x}")
            result["data_bytes"] += len(raw)
            continue
        if not instruction or "unknown instruction" in instruction or instruction.startswith("<"):
            raise ValueError(f"incomplete r3 decoding at {name}:{pc:#x}: {instruction}")
        result["instructions"] += 1
        direct, indirect, table = DIRECT.search(instruction), INDIRECT.search(instruction), TABLE.search(instruction)
        entry = {"pc": hex(pc), "instruction": instruction}
        if direct:
            offset = int(direct[2], 16 if "x" in direct[2].lower() else 10)
            target = cursor + offset
            annotation = ANNOTATION.search(instruction)
            if annotation and int(annotation[1], 16) != target:
                raise ValueError(f"inconsistent branch annotation at {name}:{pc:#x}: {instruction}")
            entry.update(kind=direct[1], target=hex(target),
                         symbols=sorted(n for n, (a, z) in symbols.items() if a == target and z))
            result["direct_transfers"].append(entry)
            if load <= pc < lease_end and not load <= target < lease_end:
                result["errors"].append(f"{name} relative {direct[1]} at {pc:#x} leaves copied code for {target:#x}")
            if any(start <= target < end for start, end, _ in tables):
                result["errors"].append(f"{name} relative {direct[1]} at {pc:#x} enters switch data at {target:#x}")
        elif indirect:
            target = absolute_entry(rows, index, indirect[2])
            if target is None:
                result["unresolved_register_transfers"].append(entry)
            else:
                entry.update(target=hex(target),
                             symbols=sorted(n for n, (a, z) in symbols.items() if a == target and z))
                result["absolute_register_transfers"].append(entry)
        elif table:
            adjacent = next((t for t in tables if t[0] == cursor), None)
            entry["table"] = adjacent[2] if adjacent else None
            entry["resolution"] = "reported; table target/index semantics outside this direct-transfer audit"
            result["table_transfers"].append(entry)
            if adjacent is None:
                result["errors"].append(f"{name} table transfer at {pc:#x} lacks adjacent labelled data")
        elif re.search(r"\b(?:call|goto|tb[bh])\b", instruction):
            raise ValueError(f"unrecognized transfer at {name}:{pc:#x}: {instruction}")
    if cursor != begin + size:
        raise ValueError(f"incomplete function decoding: {name}, ended at {cursor:#x}, expected {begin+size:#x}")
    return result


def check_source_calls(source, caller, callees):
    source = re.sub(r"/\*.*?\*/|//[^\n]*", "", source, flags=re.S)
    match = re.search(r"\b" + re.escape(caller) + r"\s*\([^{};]*\)\s*\{", source)
    if not match:
        raise ValueError(f"missing source function {caller}")
    start, depth, end = match.end(), 1, match.end()
    while end < len(source) and depth:
        depth += (source[end] == "{") - (source[end] == "}")
        end += 1
    if depth:
        raise ValueError(f"unbalanced source function {caller}")
    body = source[start:end - 1]
    checks = []
    for callee in callees:
        count = len(re.findall(r"\bFM1_XIP_ENTRY\s*\(\s*" + re.escape(callee) + r"\s*\)\s*\(", body))
        direct = len(re.findall(r"\b" + re.escape(callee) + r"\s*\(", body))
        checks.append({"caller": caller, "callee": callee, "explicit_xip_calls": count,
                       "unwrapped_calls": direct, "pass": count > 0 and direct == 0})
    return checks


def audit(elf, toolchain, source_root):
    symbols = read_symbols(tool(toolchain, "nm"), elf)
    missing = [name for name in BOUNDARIES if name not in symbols]
    if missing:
        raise ValueError("missing linker boundaries: " + ", ".join(missing))
    names = select_functions(symbols)
    address = lambda name: symbols[name][0]
    load, hot_end, lease_end = map(address, ("_s1_hot_load", "_s1_hot_load_end", "_delay_lease_load_end"))
    start, limit, exec_end = map(address, ("_s1_hot_start", "_s1_hot_limit", "_delay_lease_exec_end"))
    delta = start - load
    if not (load < hot_end < lease_end <= address("_etext") and
            limit - hot_end == delta and exec_end - lease_end == delta):
        raise ValueError("copied islands do not share the expected relocation delta")
    tables = table_ranges(symbols)
    disassembly = subprocess.check_output([
        tool(toolchain, "objdump"), "-d", "--mcpu=r3",
        f"--start-address={min(address(name) for name in names):#x}",
        f"--stop-address={max(sum(symbols[name]) for name in names):#x}", str(elf)], text=True)
    rows = decode(disassembly)
    report = {"elf": str(elf.resolve()), "elf_sha256": hashlib.sha256(elf.read_bytes()).hexdigest(),
              "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              "copied_load_range": [hex(load), hex(lease_end)],
              "copied_exec_range": [hex(start), hex(exec_end)], "relocation_delta": delta,
              "functions": {}, "source": {}, "source_wrapper_checks": [], "errors": [],
              "scope": "Direct calls/gotos in named dispatch/helper families plus explicit source XIP wrappers. Register/table transfers are separately reported, not a full dynamic closure proof."}
    for name in names:
        begin, size = symbols[name]
        if not hot_end <= begin < begin + size <= lease_end:
            report["errors"].append(f"{name} is not fully inside the copied delay lease")
        result = inspect_function(name, begin, size, rows, symbols, load, lease_end, tables)
        report["functions"][name] = result
        report["errors"].extend(result["errors"])
    report["absent_optional_families"] = [name for name in HELPERS if not any(
        n == name or n.startswith(name + ".") for n in names)]
    for relative, calls in SOURCE_CALLS.items():
        path = source_root / relative
        raw = path.read_bytes()
        report["source"][relative] = {"sha256": hashlib.sha256(raw).hexdigest()}
        for caller, callees in calls.items():
            checks = check_source_calls(raw.decode(), caller, callees)
            report["source_wrapper_checks"].extend(checks)
            report["errors"].extend(f"{c['caller']} → {c['callee']} lacks an exclusive explicit XIP wrapper"
                                    for c in checks if not c["pass"])
    report["source_commit"] = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=source_root, text=True).strip()
    report["source_status"] = subprocess.check_output(
        ["git", "status", "--porcelain", "--", *SOURCE_CALLS], cwd=source_root, text=True).strip()
    report["source_identity_note"] = "Source hashes/commit are recorded; the parent build receipt must bind this source to the ELF."
    report["result"] = "FAIL" if report["errors"] else "PASS"
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("elf", type=Path)
    parser.add_argument("--toolchain", type=Path, default=os.environ.get("JIELI_TOOLCHAIN"))
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--json", type=Path, required=True)
    args = parser.parse_args()
    if args.toolchain is None:
        parser.error("supply --toolchain or JIELI_TOOLCHAIN")
    try:
        report = audit(args.elf, args.toolchain, args.source_root)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        report = {"result": "FAIL", "errors": [str(error)], "elf": str(args.elf)}
    args.json.write_text(json.dumps(report, indent=2) + "\n")
    print(f"Native dispatch audit {report['result']} (direct transfers + source XIP wrappers)")
    if "elf_sha256" in report:
        print(f"  ELF SHA256 {report['elf_sha256']}")
    for name, data in report.get("functions", {}).items():
        print(f"  {name}: {data['instructions']} instructions, {data['data_bytes']} table bytes, "
              f"{len(data['direct_transfers'])} direct, {len(data['absolute_register_transfers'])} immediate register, "
              f"{len(data['unresolved_register_transfers'])} unresolved register, {len(data['table_transfers'])} table transfers")
    for error in report["errors"]:
        print("  ERROR: " + error)
    return 0 if report["result"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
