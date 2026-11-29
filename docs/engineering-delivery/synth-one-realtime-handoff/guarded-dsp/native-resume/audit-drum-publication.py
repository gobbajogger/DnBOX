#!/usr/bin/env python3
"""Check native drum owner stores, direct-helper targets, and guarded range."""
import argparse
import hashlib
import re
import subprocess
from pathlib import Path

HAT = (20, 24, 48, 52, 64, 60, 108, 112, 88, 92, 96, 100, 104, 120, 128, 136,
       68, 72, 140, 144, 148, 154, 155)
TOM = (124, 120, 152, 16, 12, 44, 0, 52, 48, 80, 4, 88, 84, 116, 8,
       248, 252, 256, 260)
CLAP = (44, 48, 72, 76, 0, 8, 16, 24, 80, 84, 88, 96, 100, 108, 112)
OP = re.compile(r"^\s*([0-9a-f]+):\s+(?:[0-9a-f]{2} )+\s+(.*?)\s*$")
BASE = r"(?:r\d+|sp)"
NUM = r"-?(?:0x[0-9a-f]+|\d+)"
DEST = re.compile(r"^([bdh]?)(?:\[)(" + BASE + r")(?:\+(" + NUM + r"))?\]\s*[+\-]?= ")
MULTI = re.compile(r"^\[(r\d+)\+\] = \{(r\d+(?:, r\d+)*)\}$")
STACK_SRC = re.compile(r"^\[sp(?:\+(" + NUM + r"))?\]$")
INDEXED = re.compile(r"\[(\+\+)?(r\d+)(\+\+)?=(" + NUM + r")\]")
EXPR = re.compile(r"^(" + BASE + r")(?:\s*([+-])\s*(" + NUM + r"))?$")
ASSIGN = re.compile(r"^(r\d+(?:_r\d+)?) (=|\+=|-=|\*=|\^=|\|=|&=|<<=|>>=|>>>=) (.*)$")
CALL = re.compile(r"^call\s.*<([^ :]+)\s+:\s+([0-9a-f]+)\s*>")
BRANCH = re.compile(r"\bgoto\b.*<[^ :]+\s*:\s*([0-9a-f]+)\s*>")


def signed_int(value):
    return int(value, 0) if value else 0


def symbols(elf):
    table = subprocess.check_output(["nm", "-anS", elf], text=True, stderr=subprocess.DEVNULL)
    return {r[-1]: (int(r[0], 16), int(r[1], 16) if len(r) == 4 else None)
            for line in table.splitlines() if len(r := line.split()) in (3, 4)}


def decode(elf, objdump, sym):
    start, size = sym
    dis = subprocess.check_output([objdump, "-d", "--mcpu=r3", f"--start-address={start:#x}",
                                  f"--stop-address={start + size:#x}", elf], text=True)
    return [(int(r[1], 16), r[2].removesuffix("#").strip())
            for line in dis.splitlines() if (r := OP.match(line))
            and start <= int(r[1], 16) < start + size]


def transfer(instruction, regs, locals_):
    """Track address provenance through moves, stack spills and call ABI."""
    if instruction.startswith("call "):
        for ix in range(4):
            regs.pop(f"r{ix}", None)
    indexed = INDEXED.search(instruction)
    if indexed and (reg := indexed[2]) in regs:
        base, prior = regs[reg]
        delta = signed_int(indexed[4])
        regs[reg] = (base, prior + delta)
        displacement = -delta if indexed[3] else 0
        operand = f"[{reg}+{displacement}]" if displacement else f"[{reg}]"
        instruction = instruction[:indexed.start()] + operand + instruction[indexed.end():]
    if pair := MULTI.match(instruction):
        register = pair[1]
        if register in regs and regs[register][0] == "owner":
            return (regs[register][1], 4 * len(pair[2].split(",")))
    if match := DEST.match(instruction):
        width, register, text_offset = match.groups()
        offset = signed_int(text_offset)
        if register == "sp":
            right = instruction[match.end():]
            if width == "d" and re.fullmatch(r"r\d+_r\d+", right):
                low, high = right.split("_")
                locals_[offset] = regs.get(low)
                locals_[offset + 4] = regs.get(high)
            else:
                locals_[offset] = regs.get(right)
        elif register in regs and regs[register][0] == "owner":
            return (regs[register][1] + offset, {"b": 1, "h": 2, "": 4, "d": 8}[width])
    if match := ASSIGN.match(instruction):
        dest, op, right = match.groups()
        value = None
        if op == "=":
            if expr := EXPR.fullmatch(right):
                source, sign, delta = expr.groups()
                at = signed_int(delta) * (-1 if sign == "-" else 1)
                if source == "sp":
                    value = ("stack", at)
                elif source in regs:
                    value = (regs[source][0], regs[source][1] + at)
            elif source := STACK_SRC.fullmatch(right):
                value = locals_.get(signed_int(source[1]))
        elif op in ("+=", "-=") and dest in regs and re.fullmatch(NUM, right):
            base, prior = regs[dest]
            value = (base, prior + signed_int(right) * (-1 if op == "-=" else 1))
        for register in dest.split("_"):
            regs.pop(register, None)
        if value is not None:
            regs[dest] = value
    return None


def audit(elf, objdump, syms, name, owner, expected, out, hot):
    code = decode(elf, objdump, syms[name])
    regs, locals_ = ({owner: ("owner", 0)} if owner else {}), {}
    writes = []
    calls = []
    for at, instruction in code:
        write = transfer(instruction, regs, locals_)
        if write is not None:
            writes.append((at, *write))
        if call := CALL.match(instruction):
            target = int(call[2], 16)
            assert hot[0] <= target < hot[1], (name, hex(at), instruction)
            calls.append((call[1], target))
    print(f"{name} {syms[name][0]:#010x}, {syms[name][1]} B, {len(writes)} owner store(s)")
    if out:
        (out / f"{name}.dis").write_text("".join(f"{at:#010x} {op}\n" for at, op in code))
    for at, offset, size in writes:
        print(f"  {at:#010x} owner + {offset:3d}, {size} B")
    for symbol, target in calls:
        print(f"  guarded call {symbol} {target:#010x}")
    comparable = [(offset, size) for _, offset, size in writes]
    assert comparable == expected, (name, comparable, expected)
    if writes:
        last_branch = max((at for at, inst in code if BRANCH.search(inst)), default=0)
        assert writes[0][0] > last_branch, (name, "owner store before scalar epilogue")
    return {symbol for symbol, _ in calls}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("elf", type=Path)
    p.add_argument("objdump", type=Path)
    p.add_argument("--dump", type=Path)
    p.add_argument("--scalar", action="store_true", help="check the original C4 scalar epilogues")
    args = p.parse_args()
    if args.dump:
        args.dump.mkdir(exist_ok=True, parents=True)
    syms = symbols(args.elf)
    print(f"ELF {hashlib.sha256(args.elf.read_bytes()).hexdigest()}")
    hot = (syms["_s1_hot_load"][0], syms["_s1_hot_load_end"][0])
    print(f"Guarded hot range {hot[0]:#010x}–{hot[1]:#010x}")
    expected = {
        "hat_run" if args.scalar else "hat_run_split":
            ("r0", [(offset, 4 if i < 21 else 1) for i, offset in enumerate(HAT)]),
        "d9_tom_sweep_three": ("r0", [(offset, 4) for offset in TOM]),
    }
    if not args.scalar:
        expected |= {"hat_split_gate": ("r0", []), "hat_split_shell": ("r0", []),
                     "d9_tom_seed_partial": (None, []), "d9_tom_add_partial": (None, []),
                     "d9_tom_finish_tile": (None, [])}
    split_clap = "cp_run_split" in syms
    expected["cp_run_split" if split_clap else "cp_run"] = (
        "r0", [(offset, 4 if i + 1 < len(CLAP) else 1) for i, offset in enumerate(CLAP)])
    if split_clap:
        expected["cp_split_source"] = ("r0", [])
    calls = {}
    for name, (owner, writes) in expected.items():
        at, size = syms[name]
        assert hot[0] <= at < at + size <= hot[1], (name, at, size)
        calls[name] = audit(args.elf, args.objdump, syms, name, owner, writes, args.dump, hot)
    if not args.scalar:
        assert calls["hat_run_split"] >= {"hat_split_gate", "hat_split_shell"}
        assert calls["d9_tom_sweep_three"] >= {"d9_tom_seed_partial", "d9_tom_add_partial",
                                               "d9_tom_finish_tile"}
    if split_clap:
        assert "cp_split_source" in calls["cp_run_split"]
    print("PASS ordered scalar owner publication and guarded direct calls.")


if __name__ == "__main__":
    main()
