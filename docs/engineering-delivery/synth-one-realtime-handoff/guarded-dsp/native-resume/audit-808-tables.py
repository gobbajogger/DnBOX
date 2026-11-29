#!/usr/bin/env python3
"""Audit PI32 relative dispatch tables in the exact full-808 code island."""
import argparse
from pathlib import Path
import re
import subprocess

OP = re.compile(r"^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2} +)+)\s*(.*)$")
TABLE = re.compile(r"^\.GJTI[LS]\d+_[0-9_]+:$")
TABLE_OP = re.compile(r"^(tbb|tbh) \[(r\d+)\]$")
TABLE_DATA = re.compile(r"^< (\d+) : 0x[0-9A-Fa-f]+ >$")
BOUND = re.compile(r"^if \((r\d+)\s*(>=|>)\s*(\d+)\) goto\b")
SHIFT = re.compile(r"^(r\d+) = (r\d+) << 1(?:\s+#)?$")
TARGET = re.compile(r":\s*([0-9a-f]+)\s*>$")
SITES = ("d8_render", "voice_run", "lane_mix", "cy_run", "hat_run")


def audit(elf, tool, allow_xip_review):
    symbols = {}
    for row in subprocess.check_output(
        ["nm", "-n", "-S", elf], text=True, stderr=subprocess.DEVNULL
    ).splitlines():
        words = row.split()
        if len(words) in (3, 4):
            symbols[words[-1]] = (int(words[0], 16), int(words[1], 16) if len(words) == 4 else 0)
    low = symbols["_s1_hot_load"][0]
    high = symbols["_s1_hot_load_end"][0]
    for name in SITES:
        start, n = symbols[name]
        assert n and (allow_xip_review or low <= start < start+n <= high), (name, hex(start), n)
        print(f"{name} {start:#010x} {n} bytes")
    dis = subprocess.check_output([tool, "-d", "--mcpu=r3", elf], text=True).splitlines()
    rows = []
    for i, line in enumerate(dis):
        if m := OP.match(line):
            rows.append((i, int(m[1], 16), bytes.fromhex(m[2]), m[3]))
    executable = {pc for _, pc, _, asm in rows if not TABLE_DATA.fullmatch(asm)}
    functions = sorted((pc, pc+n, name) for name, (pc,n) in symbols.items() if n and pc < 0x02090000)
    found = 0
    ranges = [(symbols[k][0], sum(symbols[k])) for k in SITES] if allow_xip_review else [(low, high)]
    for index, (row, pc, raw, asm) in enumerate(rows):
        if not any(start <= pc < end for start, end in ranges) or not (op := TABLE_OP.fullmatch(asm)):
            continue
        found += 1
        owner = next((entry for entry in reversed(functions) if entry[0] <= pc < entry[1]), None)
        assert owner is not None, (hex(pc), asm)
        _, limit, name = owner
        width = 2 if op[1] == "tbh" else 1
        assert len(raw) == 2, (hex(pc), asm)
        next_pc = pc + 2
        label_range = dis[row+1:rows[index+1][0]]
        assert any(TABLE.fullmatch(line) for line in label_range), (hex(pc), label_range)
        targets = []
        for _, at, data, syntax in rows[index+1:]:
            if not (parsed := TABLE_DATA.fullmatch(syntax)):
                break
            assert at == next_pc + len(targets)*width and len(data) == width, (hex(at), data)
            assert int.from_bytes(data, "little") == int(parsed[1]), (hex(at), data, parsed[1])
            target = next_pc + 2*int(parsed[1])
            assert target in executable and owner[0] <= target < limit, (name, hex(pc), hex(target))
            assert allow_xip_review or low <= target < high, (name, hex(pc), hex(target))
            targets.append(target)
        assert targets and min(targets) >= next_pc + len(targets)*width, (name, hex(pc), targets)

        # The compiler emits a bounded unsigned index, optionally scaled for a
        # halfword table. Verify the scaling and that control cannot jump into
        # the path following the bounds check.
        index_reg = op[2]
        upper_pc = pc
        if width == 2:
            for _, at, _, text in reversed(rows[max(0,index-12):index]):
                if (shift := SHIFT.fullmatch(text)) and shift[1] == index_reg:
                    index_reg = shift[2]
                    upper_pc = at
                    break
            else:
                raise AssertionError((name, hex(pc), "no reviewed index scaling"))
        guard_pc = None
        for _, at, _, text in reversed(rows[max(0,index-16):index]):
            if at >= upper_pc:
                continue
            if (bound := BOUND.match(text)) and bound[1] == index_reg:
                upper = int(bound[3]) + (bound[2] == ">")
                assert 0 < upper <= len(targets), (name, hex(pc), hex(at), upper, len(targets))
                assert (skip := TARGET.search(text)) and int(skip[1], 16) >= next_pc+len(targets)*width
                guard_pc = at
                break
        assert guard_pc is not None, (name, hex(pc), "no reviewed index bound")
        for _, source, _, candidate in rows:
            if "goto " in candidate and (target := TARGET.search(candidate)):
                assert not guard_pc < int(target[1], 16) <= pc, (name, hex(source), candidate)
        print(f"{name} {op[1]} {pc:#010x}, unsigned bound {upper}, {len(targets)} table targets, all internal")
    print(f"Validated {found} relative table branches")


if __name__ == "__main__":
    inputs = argparse.ArgumentParser(description=__doc__)
    inputs.add_argument("elf", type=Path)
    inputs.add_argument("objdump", type=Path)
    inputs.add_argument("--allow-xip-review", action="store_true")
    values = inputs.parse_args()
    audit(values.elf, values.objdump, values.allow_xip_review)
