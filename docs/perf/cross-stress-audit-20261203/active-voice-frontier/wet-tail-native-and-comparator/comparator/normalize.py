"""Pinned Pro light-state relocation proof. Not a general pointer scanner."""
import hashlib
import subprocess
from pathlib import Path

SCHEME="dnbox/pro-tag33-wet-tail/light-typed-reloc-v2/sha256"
BASE_SHA="2c05d9eeee8788c4635182b7fa840e52ba7a93e3a801a3913d1482e68a524482"
COPY_SHA="459ffac5570c4c01cf87d13dc1b312e27e74cd38049000f3e3a9ed0f083073c8"
LINEAR_SHA="bc3b8e72994aceacbfa27a8b7260499e4ae152c73bbbed492e3fff21d5a00dbb"
IMAGES=(BASE_SHA,COPY_SHA,LINEAR_SHA)
REGIONS={
 "seq":(0x1c3dee0,440),"original_bass":(0x1c61e88,10688),"d909":(0x1c64848,7612),
 "d808":(0x1c66604,3652),"fx":(0x1c67568,18316),"brk":(0x1c6bd00,5748),"mst":(0x1c6d374,664),
}
POINTER_FIELDS={
 "original_bass":{0x934:"rva_off",0x9d0:"s1c_init.wap_len",0x1e14:"rva_off",0x1eb0:"s1c_init.wap_len"},
 "d909":{0xdd0:"x0x_smp_hh",0xe58:"x0x_smp_hh",0xee0:"x0x_smp_crash",0xf68:"x0x_smp_ride"},
 "fx":{0x4700:"_delay_ring_start"},"brk":{0x166c:"s_brk_accepted"},
}
_TARGETS={
 "rva_off":(0x206f7b0,0x206f7f0,0x206f8e0,10,"OBJECT"),
 "s1c_init.wap_len":(0x206f7ba,0x206f7fa,0x206f8ea,6,"OBJECT"),
 "x0x_smp_hh":(0x20836bd,0x20836fd,0x20837ed,10125,"OBJECT"),
 "x0x_smp_crash":(0x207865f,0x207869f,0x207878f,21650,"OBJECT"),
 "x0x_smp_ride":(0x207daf1,0x207db31,0x207dc21,23500,"OBJECT"),
 "s_brk_accepted":(0x205bb72,0x205bba6,0x205bbd6,82,"FUNC"),
 "_delay_ring_start":(0x1c14764,0x1c147ac,0x1c147c8,0,"NOTYPE"),
 "_delay_ring_end":(0x1c3b224,0x1c3b26c,0x1c3b288,0,"NOTYPE"),
}
_SHA=lambda b:hashlib.sha256(b).hexdigest()

def verify_pair(left, right):
    """Verify exact compiled images and ELF symbols/immutable target payload."""
    pairs={}
    for which,path in enumerate((left,right)):
        elf=Path(path).read_bytes()
        expected=_SHA(elf)
        if (which==0 and expected!=BASE_SHA) or (which==1 and expected not in IMAGES[1:]):
            raise ValueError(f"unexpected ELF hash: {path}")
        side=IMAGES.index(expected)
        want={k:(v[side],v[-2],v[-1]) for k,v in _TARGETS.items()}
        want.update({k:(a,n,"OBJECT") for k,(a,n) in REGIONS.items()})
        s={}
        for line in subprocess.check_output(["readelf","-sW",path],text=True).splitlines():
            w=line.split()
            if len(w)==8 and w[-1] in want:
                if w[-1] in s: raise ValueError(f"duplicate ELF symbol {w[-1]}")
                s[w[-1]]=(int(w[1],16),int(w[2]),w[3])
        if s!=want: raise ValueError("ELF symbols do not match pinned schema")
        # .text section VA/file offset verified by readelf -SW for pinned ELFs.
        pairs[expected]={k:elf[a-0x2000120+0x1720:a-0x2000120+0x1720+n]
                        for k,(a,n,_) in s.items() if k in _TARGETS and n}
    if pairs[BASE_SHA]!=pairs[expected]: raise ValueError("canonical target payload changed")
    return {k:_SHA(blob) for k,blob in pairs[BASE_SHA].items()}

def signature(region, data, elf_sha, *, span_name="stage0"):
    """Only proven fields and expected targets are normalized. Unknown targets fail.

    For other arm modes, null fields, Chicago/other programs or images, require a
    separate schema. The scope label is included to prevent terminal/stage cross-use.
    """
    if elf_sha not in IMAGES:
        raise ValueError("unknown image; pointer schema not applicable")
    if region not in REGIONS or len(data)!=REGIONS[region][1]:
        raise ValueError("unexpected region or length")
    if region=="fx" and int.from_bytes(data[0x4704:0x4708],"little")!=79200:
        raise ValueError("unexpected delay-ring geometry")
    normalized=bytearray(data)
    mapped=[]
    side=IMAGES.index(elf_sha)
    for off,symbol in sorted(POINTER_FIELDS.get(region,{}).items()):
        value=int.from_bytes(data[off:off+4],"little")
        if value!=_TARGETS[symbol][side]:
            raise ValueError(f"unknown or unexpected pointer in {region}+{off:#x}: {value:#x}, expected {symbol}")
        normalized[off:off+4]=b"\0"*4
        mapped.append(f"{off:x}={symbol}")
    domain="\0".join([SCHEME,span_name,region,*mapped]).encode()+b"\0"
    return _SHA(domain+normalized)

def sample_state(ram, elf_sha, *, span_name):
    """Capture seven explicit ranges plus mutable delay backing, not all DSP RAM.

    Read the ranges at the same completed/quiescent marker; a live DMA capture
    must not mix bytes from different phases. Do not use signature(fx) alone.
    """
    out={k:signature(k,ram[a-0x1c00000:a-0x1c00000+n],elf_sha,span_name=span_name)
         for k,(a,n) in REGIONS.items()}
    side=IMAGES.index(elf_sha)
    a=_TARGETS["_delay_ring_start"][side]-0x1c00000
    z=_TARGETS["_delay_ring_end"][side]-0x1c00000
    if len(ram)<z or z-a!=158400: raise ValueError("delay-ring lease outside RAM")
    out["_delay_ring_contents"]= _SHA(ram[a:z])
    return out


def terminal_light_state(ram, elf_sha):
    return sample_state(ram, elf_sha, span_name="terminal")
