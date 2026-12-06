"""Classify linker-domain markers against an exact PI32 ELF."""
from pathlib import Path
from pi32v2isa import codec, elf, table
import argparse
import json

if not __debug__:
    raise RuntimeError("domain verification must not run with Python -O")

LIMITS=("_s1_hot_load","_s1_hot_load_end","_delay_lease_load_end")

def in_copy(lo,hi,i,limits):
    assert lo < hi, (lo,hi)
    assert not any(lo < boundary < hi for boundary in limits), ("straddled copied-code boundary",lo,hi)
    return int(limits[i] <= lo < hi <= limits[i+1])

def uses(obj):
    return sorted((s.name,pc,r,name,add) for s in obj.sections for pc,r,name,add in s.relocs
                  if name.startswith(("_dnbox_perm_","_dnbox_lease_")))

def domains(path,check=False,against=None):
    obj=elf.read(path.read_bytes()); symbols={}
    assert obj.e_machine==elf.EM_PI32V2 and obj.e_type==2
    if against:
        assert uses(obj)==uses(elf.read(against.read_bytes())), "domain-use set changed between links"
    for s in obj.symbols:
        if s.name: symbols.setdefault(s.name,[]).append(s)
    marks={}
    names={r[2] for sec in obj.sections for r in sec.relocs
                    if r[2].startswith(("_dnbox_perm_", "_dnbox_lease_"))}
    assert names
    assert all(r[1] == 5 and r[3] == 0 for sec in obj.sections for r in sec.relocs if r[2] in names)
    assert all(len(symbols[k])==1 for k in LIMITS)
    limits=[symbols[k][0].value for k in LIMITS]
    assert 0x02000120 <= limits[0] < limits[1] < limits[2] < 0x02090000
    for marker in sorted(names):
        _,_,dom,fn=marker.split('_',3)
        choices=[s for s in symbols.get(fn,[]) if s.type==elf.STT_FUNC and s.shndx and s.size]
        assert len(choices)==1, (marker, choices)
        fn=choices[0]
        val=fn.value
        assert 0 < fn.shndx < len(obj.sections) and obj.sections[fn.shndx].flags & elf.SHF_EXECINSTR
        v=in_copy(val,val+fn.size,0 if dom=="perm" else 1,limits)
        if check:
            actual=symbols[marker]
            assert len(actual)==1 and actual[0].shndx==elf.SHN_ABS and actual[0].bind==elf.STB_GLOBAL, marker
            assert actual[0].value==v, (marker,actual[0].value,v)
        marks[marker]={"in_copy":v,"target":val}
    if check:
        tab=table.load()
        for sec in obj.sections:
            for pc, kind, marker, add in sec.relocs:
                if marker not in marks:
                    continue
                off=pc-sec.addr
                assert 0<=off and off+6<=len(sec.data), (sec.name,pc)
                ins,args=codec.decode(tab,bytes(sec.data[off:off+6]))[:2]
                assert ins.id=="li.u32" and args["n"]==marks[marker]["in_copy"], (pc,marker)
    return marks

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("elf",type=Path)
    ap.add_argument("--emit",type=Path)
    ap.add_argument("--check",action="store_true")
    ap.add_argument("--against",type=Path,help="Compare exact marker relocation uses to the blank link")
    a=ap.parse_args()
    m=domains(a.elf,a.check,a.against)
    if a.emit:
        a.emit.write_text("".join(f"{k} = {v['in_copy']};\n" for k,v in m.items()))
    print(json.dumps(m,indent=2,sort_keys=True))

if __name__=="__main__": main()
