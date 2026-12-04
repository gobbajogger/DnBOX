"""Generate an unlike-preset screening matrix; rows start as unexecuted."""
import argparse
from collections import Counter
import csv
import ctypes as C
from hashlib import sha256
import json
from pathlib import Path
import struct
import zlib

def pairs(order):
    labels=dict(order)
    if len(labels)!=len(order) or len(order)%2 or (order and max(Counter(labels.values()).values())>len(order)//2):
        raise ValueError("preset IDs must be unique and payloads pairable")
    pending=list(order); out=[]
    while pending:
        i,category=pending.pop(0)
        other=next((n for n,(_,c) in enumerate(pending) if c!=category),None)
        if other is not None:
            out.append((i,pending.pop(other)[0]))
        else:
            # Same-payload suffix. Precondition guarantees enough previous
            # pairs with two different non-suffix labels to distribute it.
            j,_=pending.pop(0)
            k=next(n for n, (a,b) in reversed(list(enumerate(out))) if labels[a]!=category and labels[b]!=category)
            a,b=out[k]
            out[k]=(a,i)
            out.append((b,j))
    return out

def runs(schedule, profile='stress'):
    out=[dict(pair=i,model=model,bass_a=a,bass_b=b,profile=profile,
                 duration_ms=8500,status='not_run')
            for i,(x,y) in enumerate(schedule,1)
            for model in ('pro','elite')
            for a,b in ((x,y),(y,x))]
    for index,row in enumerate(out):row['shard']=1+index//7
    return out

def inventory(data, library):
    if len(data)<32 or struct.unpack_from('<I',data,12)[0]!=len(data) or zlib.crc32(data[32:])!=struct.unpack_from('<I',data,16)[0]:
        raise ValueError('pack length or CRC mismatch')
    lib=C.CDLL(str(library.resolve()))
    b=C.create_string_buffer(data)
    lib.s1pack_programs.argtypes=(C.c_void_p,C.c_uint32)
    lib.s1pack_programs.restype=C.c_uint
    cb=C.CFUNCTYPE(None,C.c_void_p,C.c_uint,C.c_float)
    lib.s1pack_read.argtypes=(C.c_void_p,C.c_uint,C.c_void_p,cb,C.c_void_p)
    for i in range(lib.s1pack_programs(b,len(data))):
        writes=[]
        @cb
        def emit(_,parameter,value):
            writes.append(struct.pack('<If',parameter,value))
        name=C.create_string_buffer(48)
        n=lib.s1pack_read(b,i,name,emit,None)
        if n!=144 or len(writes)!=144:raise ValueError(f'bad payload for program {i+1}')
        yield i+1,sha256(b''.join(writes)).hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for x in ('pack','library','ranking'):p.add_argument(x,type=Path)
    p.add_argument('--profile',choices=('stress','authored'),default='stress')
    arg=p.parse_args()
    data=arg.pack.read_bytes()
    labels=dict(inventory(data,arg.library))
    if len(labels)!=906:raise ValueError('wrong catalog size')
    ranked={}
    with arg.ranking.open() as f:
        for r in csv.DictReader(f):
            index=int(r['program'])
            if index in ranked:raise ValueError('duplicate cost rank input')
            ranked[index]=max(int(r[n]) for n in ('wet-ftz_onset_p90_ns','wet-ftz_steady_p95_ns','wet-ftz_release_p90_ns'))
    if ranked.keys()!=labels.keys():raise ValueError('ranking must cover the exact catalog')
    order=sorted(labels.items(),key=lambda p:(-ranked[p[0]],p[0]))
    result=runs(pairs(order),arg.profile)
    coverage=Counter((r['model'], lane, r[lane]) for r in result for lane in ('bass_a','bass_b'))
    assert len(result)==1812 and len(coverage)==3624 and set(coverage.values())=={1}
    assert all(labels[r['bass_a']]!=labels[r['bass_b']] for r in result)
    print(json.dumps(dict(schema='s1-native-bank-screen-plan-1',pack_sha256=sha256(data).hexdigest(),
          historical_host_rank_sha256=sha256(arg.ranking.read_bytes()).hexdigest(),unique_ordered_payloads=len(set(labels.values())),
          status='planned_only',required_witness=dict(stress='six sounding voices per lane plus wet Delay and Room',authored='preserve factory voicing, ARP and inserts',
            all_profiles='both drum kits and BREAK active; matched content/controller/inputs; complete independent DMA; peak, guard and firmware-late separately'),
          rows=result),separators=(',',':')))
if __name__=='__main__':main()
