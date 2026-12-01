"""Resolve this private fixture's public parameter names from the frozen engine's C enum."""
import re
import struct

def parameters(source,header):
    body=re.search(r'enum\s*\{\s*(I1\s*,[^{}]*?\bKTRK)\s*\};',source).group(1)
    ids={}
    public={name:int(value) for name,value in re.findall(r"\b(S1C_P_\w+)\s*=\s*(\d+)",header)}
    value=-1
    for field in body.split(','):
        match=re.fullmatch(r'\s*(\w+)(?:\s*=\s*(\w+)(?:\s*\+\s*(\d+))?)?\s*',field)
        if not match:raise ValueError(field)
        name,base,offset=match.groups()
        value=(ids[base] if base in ids else public[base])+int(offset or 0) if base else value+1
        ids[name]=value
    assert len(set(ids.values()))==len(ids) and ids['KTRK']==149
    return ids

def verify(source, header, fixture, image_segments, symbols):
    ids=parameters(source,header)
    used=sorted(set(re.findall(r'\bPARAM_(\w+)\b',fixture)))
    def table(name,length):
        address,size=symbols[name]
        assert size==length
        for start,data in image_segments:
            if start<=address and address+size<=start+len(data):
                return data[address-start:address-start+size]
        raise ValueError(name)
    smap=list(struct.unpack('<150b',table('s1c_smap',150)))
    smid=list(table('s1c_smid',46))
    assert len(set(smid))==46 and all(smap[i]==(smid.index(i) if i in smid else -1) for i in range(150))
    smooth=set(re.findall(r's1c_smap\[PARAM_(\w+)\]',fixture))
    assert all(smap[ids[name]]>=0 for name in smooth)
    assert not re.search(r'\bs->(?:t|c)\[\s*[0-9]',fixture)
    return {name:{'id':ids[name],'smooth_slot':smap[ids[name]]} for name in used}
