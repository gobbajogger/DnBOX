"""Check whether exact Pro copied-code fixups fit the scratch linker reservation."""
import argparse
import hashlib
import json
from pathlib import Path
from pi32v2isa import codec, elf, table
from census import census
from disp import CALL, GOTO, decode, encode, relocate

def plan(elfpath):
    snapshot = census(elfpath)
    x = elf.read(elfpath.read_bytes())
    sym = {s.name:s.value for s in x.symbols}
    v0, v1, f0, f1 = [sym["_dnbox_diag_"+k] for k in
        ("veneer_start", "veneer_end", "fixups_start", "fixups_end")]
    assert 0x02000120 <= v0 < v1 == f0 < f1 <= snapshot["load"], "not a verified low-XIP reservation"
    assert ((v0 | v1 | f0 | f1) & 3) == 0
    text, = [s for s in x.sections if s.name == ".text"]
    for lo,hi in (v0,v1),(f0,f1):
        assert not any(text.data[lo-text.addr:hi-text.addr]), "reserved output already populated"
        assert not any(lo <= a < hi for a,_,_,_ in text.relocs), "overlaps retained relocation"
    rows = [r for r in snapshot["rows"] if r["source"] == "permanent"]
    assert not [r for r in rows if r.get("route") == "lease-policy-review"], "reclaimable lease crossing"
    assert not [r for r in rows if r.get("dest_region") == "outside" and
                not snapshot["end"] <= r["dest"] < text.addr + len(text.data)], "route escapes application text"
    far = sorted({r["dest"] for r in rows if r.get("range") == "far"})
    tn = table.load()
    def independently_decode(op, pc, dest, raw):
        ins, args = codec.decode(tn, raw)[:2]
        assert ins.id == ("call.l" if op == CALL else "goto.l")
        signed_words = (args["n"] ^ (1 << 21)) - (1 << 21)
        assert pc + 4 + 2 * signed_words == dest
    assert v0 + 4 * len(far) <= v1, "need more veneer bytes"
    veneers = {dest:v0+4*i for i,dest in enumerate(far)}
    vbytes={}
    for dest, vp in veneers.items():
        raw=encode(GOTO,vp,dest)
        independently_decode(GOTO,vp,dest,raw)
        vbytes[vp]=(dest,raw.hex())
    fixups={}
    prior_end = snapshot["load"]
    for r in rows:
        if r.get("route") != "outside-copy":
            continue
        pc, run, dst = [r[k] for k in ("pc","run_pc","dest")]
        assert prior_end <= pc and pc + 4 <= snapshot["split"], "overlapping or escaped fixup"
        prior_end = pc + 4
        old = bytes.fromhex(r["bytes"])
        op, actual = decode(old,pc)
        assert actual==dst
        chosen = veneers[dst] if r["range"]=="far" else dst
        raw = relocate(old,pc,run,dst,chosen)
        independently_decode(op,run,chosen,raw)
        assert decode(raw,run)==(op,chosen)
        fixups[pc]=[run,dst,old.hex(),raw.hex()]
    table_bytes = 16 + 12 * len(fixups)
    assert f0 + table_bytes <= f1, "integrity records do not fit"
    ambiguous = [r for r in rows if r.get("target_region") in {"permanent", "lease"}]
    return dict(elf=snapshot["elf_sha256"], xip_veneer=[v0,v1], xip_table=[f0,f1],
        entries=len(fixups), unique_veneers=len(veneers), reserve_bytes=f1-v0,
        table_bytes=table_bytes, table_remaining=f1-f0-table_bytes, veneer_remaining=v1-v0-4*len(veneers),
        pending_absolute_review=ambiguous, boot_authorized=False, fixups=fixups, veneers=vbytes)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("elf",type=Path)
    print(json.dumps(plan(p.parse_args().elf),sort_keys=True,indent=2))
