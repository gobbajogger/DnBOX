"""Generate linker statements for the experimental SRAM copy-fix fixture."""
import argparse
from pathlib import Path
import struct
import zlib
from census import census
from reserve_plan import plan

def words_for(rows, base):
    for site, data in sorted(rows.items()):
        _, _, old, new = data
        yield site-base
        yield int.from_bytes(bytes.fromhex(old),"little")
        yield int.from_bytes(bytes.fromhex(new),"little")

def emit(path, words):
    path.write_text("".join(f"LONG(0x{w:08x})\n" for w in words))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("elf",type=Path)
    p.add_argument("output",type=Path)
    args=p.parse_args()
    b=census(args.elf); d=plan(args.elf)
    before={p:x for p,x in d["fixups"].items() if p<b["split"]}
    after={p:x for p,x in d["fixups"].items() if p>=b["split"]}
    assert before and after
    assert len(before)+len(after)==d["entries"]
    h=[0x58494644,len(before),len(after)]
    body=[*words_for(before,b["load"]),*words_for(after,b["load"])]
    crc=zlib.crc32(struct.pack("<"+"I"*(len(h)+len(body)),*h,*body))
    words=[*h,crc,*body]
    assert 4*len(words)<=d["xip_table"][1]-d["xip_table"][0], "budget excludes runtime integrity records"
    ds=sorted(d["veneers"].items())
    assert [a for a,_ in ds] == list(range(d["xip_veneer"][0],d["xip_veneer"][0]+len(ds)*4,4))
    emit(args.output/"veneers.ld",[int.from_bytes(bytes.fromhex(s),"little") for _,(_,s) in ds])
    emit(args.output/"fixups.ld",words)
    print(f"Sealed {len(before)} permanent and {len(after)} lease records; {len(ds)} veneers.")

if __name__=="__main__":
    main()

