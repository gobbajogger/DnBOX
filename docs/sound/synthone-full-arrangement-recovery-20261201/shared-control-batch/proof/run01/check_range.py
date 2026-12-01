import re
import struct

def parse_trace(stdout):
    details=[]
    value=0
    for line in stdout.splitlines():
        w=re.match(r'watch 0x[0-9a-f]+: 0x[0-9a-f]+ -> (0x[0-9a-f]+)',line)
        if w:value=int(w[1],16)
        m=re.match(r'break c0 pc=(0x[0-9a-f]+).*? sp=(0x[0-9a-f]+).*?r0-11=\[([^\]]+)\]',line)
        if m:details.append((int(m[1],16),int(m[2],16),[int(x,16) for x in m[3].split(', ')],value))
    return details

def verify(row,owner,window,locations,raw,offset,batch,watched):
    copy,kind,shape,route=row
    calls=[item for item in window if item[0]==locations['voice_run_generic']]
    data=struct.unpack_from('<8I',raw,offset+16)
    result={}
    if shape==8:
        first=1 if route in (1,2,4,5) else 2 if route==3 else 0
        scalar=kind!=6 and route in (3,4)
        count=0 if kind==6 else 1 if scalar else 6-first
        mask=(1<<count)-1
        stages={1:{1,3},8:{2}}.get(kind,set())
        badroot={1:2,8:3}.get(kind,-9)
        for j in range(count):
            if not scalar and (j+first in stages or route==1 and j+first==badroot):mask&=~(1<<j)
        assert data[7]==mask,(row,data,mask)
        expected=1 if batch else mask.bit_count()
        initial=([0,0x80000000,0x3f800000,0xbe000000,0x7f7fffff,0x7f800000,0xff800000,0x7fc12345][route] if kind==6 else 0x80000000 if route==0 else 0x3e000000)
        result.update(value=data[0],terms=data[1:7],selected_mask=mask)
    elif shape==11:
        expected=16 if batch else 64
        assert data[:2]==(16,0)
    else:expected=0 if shape==9 else (1 if batch else 6)
    assert len(calls)==expected,(row,owner,len(calls),expected)
    if batch:
        loaded=[item for item in window if item[0]==locations['sum_loaded']]
        admitted=[item for item in window if item[0]==locations['admitted_voice']]
        assert len(loaded)==len(calls)
        assert len(admitted)==(mask.bit_count() if shape==8 else 6 if shape==10 else 64 if shape==11 else 0)
        records=[]
        for (_,sp,reg,at_entry),(_,frame,post,_) in zip(calls,loaded):
            expectspan=count|(256 if route==1 else 0)|(512 if scalar else 0) if shape==8 else 262 if shape==10 else 5
            assert reg[2]==expectspan and bool(reg[3])==(shape==11 or (shape==8 and route==2))
            assert (0x01cc0000<=reg[0]<0x01cd0000) if shape==11 else (0x01cd0000<=reg[0]<0x01ce0000)
            assert reg[0]<=reg[1]<reg[0]+8192
            assert frame+120==sp and post[4]==(initial if shape==8 else 0),(row,sp,frame,post[4])
            if watched==sp:assert at_entry==post[4],(row,sp,at_entry,post[4])
            records.append({'s':reg[0],'voice':reg[1],'span':reg[2],'terms':reg[3],'entry_sp':sp,'sum':post[4],'watched_before_prologue':watched==sp})
        result['entry_abi']=records
    return result
