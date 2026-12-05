import json,re,sys,hashlib
from pathlib import Path
from collections import defaultdict
d=Path(sys.argv[1])
def events(p): return [json.loads(i) for i in (p/'dma.jsonl').read_text().splitlines()]
def pcm(p,n=None):
    with (p/'pcm.raw').open('rb') as f:return f.read(n) if n else f.read()
def us(t): return round(t/2880,3)
out={}
for o in ('657-900','900-657'):
    m=d/'runs'/('rebuilt-minute-'+o); r=d/'runs'/('first-miss-trace-'+o)
    d1,d2=events(r),events(m)
    same_rows=next((i for i,(x,z) in enumerate(zip(d1[:-1],d2)) if x!=z),len(d1)-1)
    raw=pcm(r); assert raw==pcm(m,len(raw)),o
    for f in ('flash.bin','run.fwsc','midi.tape','transport.tape'):
        assert (r/f).read_bytes()==(m/f).read_bytes(),f
    y=json.loads(Path(str(m)+'.strict-minute.json').read_text())
    n=y['dma']['dma_first_failed_edge']
    e=next(z for z in d1 if z.get('seq')==n)
    e2=next(i for i,z in enumerate(d1) if z.get('seq')==n+1)
    assert same_rows>e2,(o,n,same_rows)
    t=e['scheduled_tick']; p=next(z for z in d1 if z.get('seq')==n-1)['scheduled_tick']
    jobs=[]
    for core,pc,a,b,service,flash,valid,job in re.findall(r'^span (\d+) ([0-9a-z]+) (\d+) (\d+) (\d+) (\d+) (\d+) (\d+)',(r/'run.log').read_text(),re.M):
        a,b=map(int,(a,b))
        if p<=a<t:
            jobs.append(dict(core=int(core),id=int(job),entry_pc=pc,start_relative_us=us(a-t),finish_relative_us=us(b-t),wall_us=us(b-a),flash_us=us(int(flash)),complete_within_scope=bool(int(valid))))
    out[o]=dict(pcm_prefix_sha256=hashlib.sha256(raw).hexdigest(),pcm_prefix_bytes=len(raw),identical_dma_rows=same_rows,first_shifted_edge=d1[same_rows].get("seq"),
                admission=json.loads((r/'sram-admission.json').read_text()),failed_edge=n,covered_bytes=e['covered_bytes'],jobs=jobs)
print(json.dumps(out,indent=2))
