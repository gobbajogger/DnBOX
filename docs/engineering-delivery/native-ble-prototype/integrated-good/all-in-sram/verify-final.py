"""Verify final linked placement and materialized input against the blank link."""
import argparse
import struct
from pathlib import Path
import zlib
from pi32v2isa import elf
from census import census
from importlib.machinery import SourceFileLoader
from domains import domains
plan=SourceFileLoader("reserve_permanent",str(Path(__file__).with_name("reserve-permanent.py"))).load_module().plan
if not __debug__: raise RuntimeError("do not run verification with optimization")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("blank",type=Path)
    p.add_argument("final",type=Path)
    a=p.parse_args()
    assert domains(a.blank, True)==domains(a.final, True, a.blank), "domain or exact marker use changed"
    blank, final = [census(x) for x in (a.blank,a.final)]
    assert {k:v for k,v in blank.items() if k!='elf_sha256'} == {
        k:v for k,v in final.items() if k!='elf_sha256'}, "populated ELF shifted source placements or operands"
    proof=plan(a.blank)
    assert proof["entries"] and len(proof["pending_absolute_review"])>0
    blob=elf.read(a.final.read_bytes())
    # The only absolute operands pointing into the copied shadows must be the
    # audited exact function entries; do not treat pointer constants as offsets.
    # Lease references remain their linked flash addresses (lease delta is zero).
    # Permanent dispatch uses the independently verified strong domain markers.
    lease_names={"arp_engaged","arp_params","core2_fx","fxbus_process_st","render_sub_jobs","runtime_result"}
    permanent_names={"master_process_st","nokr_dry_span","nokr_dry_tile","prepare_voice",
                     "render_serial_plan","s1u_comp_coef","s1u_crush_clock","s1u_crush_run",
                     "s1u_hp2","split_upper","voice_controls_stable","voice_run_generic",
                     "voice_run_prepared_steady_edge","xl_tick"}
    for row in proof["pending_absolute_review"]:
        name,where=row["name"],row["target_region"]
        assert row["addend"]==0 and name in (permanent_names if where=="permanent" else lease_names), row
        targets=[x for x in blob.symbols if x.name==name and x.type==elf.STT_FUNC and x.value==row["absolute"] and x.size]
        assert len(targets)==1, row
        lower,upper=(final["load"],final["split"]) if where=="permanent" else (final["split"],final["end"])
        assert lower<=targets[0].value<targets[0].value+targets[0].size<=upper, row
    secs=[next(s for s in elf.read(path.read_bytes()).sections if s.name=='.text') for path in (a.blank,a.final)]
    def window(sec,lo,hi):
        return bytes(sec.data[lo-sec.addr:hi-sec.addr])
    lo, sp, hi=[final[k] for k in ('load','split','end')]
    assert {s.name:s.value for s in blob.symbols}['_s1_hot_start']==final['ram']
    for keys in ('xip_table','xip_veneer'):
        sym0,sym1=("_dnbox_diag_"+("fixups" if keys=="xip_table" else "veneer")+q for q in ("_start","_end"))
        sy={s.name:s.value for s in blob.symbols}
        assert [sy[sym0],sy[sym1]]==proof[keys]
    sy={s.name:s.value for s in blob.symbols}
    rb, re = sy['_s1_hot_start'],sy['_s1_hot_limit']
    assert rb == 0x01c09400 and re-rb==sp-lo
    assert sy['_dnbox_native_ram_end'] <= sy['_native_audio_scratch_start'] < sy['_native_audio_scratch_end'] <= sy['_rt_start'] <= sy['_c1_end'] <= rb < re
    assert sy['_delay_ring_end']-re==158400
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
    assert len(front)==proof["entries"] and not back
    hdr=[0x58494644,len(front),0]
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
    d=Path(__file__).parent
    (d/'exact-original.bin').write_bytes(original[:sp-lo])
    (d/'exact-patched.bin').write_bytes(original_patched[:sp-lo])
    (d/'exact-fixups.bin').write_bytes(table)
    print(f'Split={sp-lo}; body bytes={hi-lo}; expected patch sites={len(front)} permanent + {len(back)} lease; veneers={len(proof["veneers"])}. Verified unchanged original fallback and final planned relocations.')

if __name__=='__main__':
    main()
