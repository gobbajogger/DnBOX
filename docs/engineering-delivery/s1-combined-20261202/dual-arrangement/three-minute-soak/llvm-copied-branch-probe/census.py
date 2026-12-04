"""Offline census of retained relocations in DnBOX's permanent/lease code."""
from collections import Counter
import argparse
import hashlib
import json
from pathlib import Path
from pi32v2isa import codec, elf, table
from disp import CALL, GOTO, decode, encode

BOUNDARY = ("_s1_hot_load", "_s1_hot_load_end", "_delay_lease_load_end", "_s1_hot_start")

def census(path):
    data = path.read_bytes()
    obj = elf.read(data)
    assert obj.e_machine == elf.EM_PI32V2 and obj.e_type == 2, "need linked PI32 ELF"
    symdefs = {}
    for s in obj.symbols:
        if s.name and s.shndx:
            symdefs.setdefault(s.name,set()).add(s.value)
    sym = {name: next(iter(v)) for name,v in symdefs.items() if len(v)==1}
    start, split, end, ram = (sym[s] for s in BOUNDARY)
    assert 0x02000120 <= start < split < end < 0x02090000 and ram == 0x01c08000
    text, = (s for s in obj.sections if s.name == ".text")
    assert text.addr <= start < end <= text.addr + len(text.data)
    assert text.relocs, "linked .text retained no relocations"
    tab = table.load()
    delta = ram - start
    counts = Counter()
    kinds = Counter()
    rows = []
    sites = set()

    def region(addr):
        return "permanent" if start <= addr < split else "lease" if split <= addr < end else "outside"

    for pc, kind, name, add in sorted(text.relocs, key=lambda r: (r[0], r[1])):
        if not start <= pc < end:
            continue
        assert pc not in sites, f"multiple relocation entries at {pc:#x}"
        sites.add(pc)
        kinds[kind] += 1
        src = region(pc)
        d = dict(pc=pc, kind=kind, name=name, addend=add, source=src)
        rows.append(d)
        off = pc - text.addr
        if kind == 5:
            ins, args = codec.decode(tab, bytes(text.data[off:off+6]))[:2]
            assert ins.id == "li.u32", f"unexpected absolute encoding at {pc:#x}"
            assert add is not None, f"unresolved implicit addend at {pc:#x}"
            assert any((v + add) & 0xffffffff == args["n"] for v in symdefs[name]), (
                f"absolute relocation inconsistent at {pc:#x}")
            counts["absolute-low32"] += 1
            counts["absolute-copied-region"] += region(args["n"]) != "outside"
            d.update(absolute=args["n"], target_region=region(args["n"]))
            continue
        assert kind == 2, f"unsupported copied-section relocation type {kind} at {pc:#x}"
        raw = text.data[off:off+4]
        ref, args = codec.decode(tab, bytes(raw))[:2]
        op, target = decode(raw, pc)
        assert ref.id == ("call.l" if op == CALL else "goto.l") and op in (CALL,GOTO)
        signed_words = (args["n"] ^ (1 << 21)) - (1 << 21)
        assert pc + 4 + 2 * signed_words == target, f"independent decoder mismatch at {pc:#x}"
        assert add is not None, f"unresolved implicit addend at {pc:#x}"
        assert any((v + add) & 0xffffffff == target for v in symdefs[name]), (
            f"relative relocation inconsistent at {pc:#x}")
        dst = region(target)
        cross = f"{src}->{dst}"
        counts[cross] += 1
        d.update(dest=target, dest_region=dst, insn=ref.id, bytes=raw.hex(), run_pc=pc+delta)
        # No SRAM source may assume the reclaimable lease remains present.
        if dst == "permanent" or src == dst == "lease":
            d["route"] = "same-copy"
            assert decode(raw, pc+delta) == (op,target+delta)
        else:
            d["route"] = "lease-policy-review" if dst == "lease" else "outside-copy"
            try:
                d["range"] = "direct-reachable"
                encode(op,pc+delta,target)
            except ValueError:
                d["range"] = "far"
            counts[d["route"]+":"+d["range"]] += 1
    assert kinds[2] and counts["outside-copy:far"], "wrong profile or missing copied-call coverage"
    far = [r for r in rows if r.get("range") == "far" and r["route"] == "outside-copy"]
    estimates = dict(
        distinct_far_targets=len({r["dest"] for r in far}),
        veneer_common_max_pc=min(r["run_pc"] + 4 + ((1 << 22) - 2) for r in far),
        veneer_bytes=(4 * len({r["dest"] for r in far})),
        nominal_fixup_record_bytes=8 * (counts["outside-copy:direct-reachable"] + counts["outside-copy:far"]),
    )
    return dict(estimates=estimates, elf_sha256=hashlib.sha256(data).hexdigest(), load=start, split=split, end=end, ram=ram,
                delta=delta, relocation_types=kinds, counts=counts, rows=rows)

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("elf",type=Path)
    out=census(p.parse_args().elf)
    print(json.dumps(out,sort_keys=True,indent=2))
