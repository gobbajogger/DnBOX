"""Verify final linked placement and materialized input against the blank link."""
import argparse
import struct
from pathlib import Path
import zlib
from pi32v2isa import elf
from census import census
from reserve_plan import plan

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("blank",type=Path)
    p.add_argument("final",type=Path)
    a=p.parse_args()
    blank, final = [census(x) for x in (a.blank,a.final)]
    assert {k:v for k,v in blank.items() if k!='elf_sha256'} == {
        k:v for k,v in final.items() if k!='elf_sha256'}, "populated ELF shifted source placements or operands"
    proof=plan(a.blank)
    blob=elf.read(a.final.read_bytes())
    secs=[next(s for s in elf.read(path.read_bytes()).sections if s.name=='.text') for path in (a.blank,a.final)]
    def window(sec,lo,hi):
        return bytes(sec.data[lo-sec.addr:hi-sec.addr])
    lo, sp, hi=[final[k] for k in ('load','split','end')]
    assert {s.name:s.value for s in blob.symbols}['_s1_hot_start']==final['ram']
    for keys in ('xip_table','xip_veneer'):
        sym0,sym1=("_dnbox_diag_"+("fixups" if keys=="xip_table" else "veneer")+q for q in ("_start","_end"))
        sy={s.name:s.value for s in blob.symbols}
        assert [sy[sym0],sy[sym1]]==proof[keys]
    initial=window(secs[0],lo,hi)
    original=window(secs[1],lo,hi)
    assert original==initial, "fallback XIP bytes changed"
    original_patched=bytearray(original)
    front=[]; back=[]
    for pc, (_,_,old,new) in sorted(proof["fixups"].items()):
        src=pc-lo
        orig=bytes.fromhex(old); dest=bytes.fromhex(new)
        assert original[src:src+4]==orig
        original_patched[src:src+4]=dest
        (front if pc<sp else back).append((src,int.from_bytes(orig,'little'),int.from_bytes(dest,'little')))
    hdr=[0x58494644,len(front),len(back)]
    words=[q for a in front+back for q in a]
    expected=struct.pack('<III',*hdr)
    body=struct.pack('<'+'I'*len(words),*words)
    crc=zlib.crc32(expected+body)
    expected += struct.pack('<I',crc)+body
    table=window(secs[1],*proof["xip_table"])
    assert table.startswith(expected) and not any(table[len(expected):])
    expected=b''.join(bytes.fromhex(v) for _,v in proof['veneers'].values())
    area=window(secs[1],*proof["xip_veneer"])
    assert area.startswith(expected) and not any(area[len(expected):])
    Path('exact-original.bin').write_bytes(original)
    Path('exact-patched.bin').write_bytes(original_patched)
    Path('exact-fixups.bin').write_bytes(table)
    print(f'Split={sp-lo}; body bytes={hi-lo}; expected patch sites={len(front)} permanent + {len(back)} lease; veneers={len(proof["veneers"])}. Verified unchanged original fallback and final planned relocations.')

if __name__=='__main__':
    main()
