from pathlib import Path
import collections,json
d=Path(__file__).resolve().parent
records=[json.loads(x) for x in (d/'old-stage-receipt.jsonl').read_text().splitlines()]
out=[]
for arm,t in zip(('stock','candidate'),records,strict=True):
    trace=d/f'replay-{arm}-xip'
    control=d/f'replay-{arm}-trace'
    for f in t['artifact_hashes']:
        assert (trace/f).read_bytes()==(control/f).read_bytes(),(arm,f)
    def extract(p,pfx):
        return [r for r in (p/'run.log').read_text().splitlines() if r.startswith(pfx)]
    for kind in ('dnbox-onset-stage,','dnbox-callback,'):
        assert extract(trace,kind)==extract(control,kind),(arm,kind)
    beg,end=t['target']
    raw=[]
    for line in extract(trace,'dnbox-xip-miss,'):
        p,*fields=line.split(',')
        tick,core,frame,phase,job,insn=map(int,fields[:-1])
        addr=int(fields[-1],16)
        assert int(beg[2])<=tick<int(end[2]) and core in (0,1) and phase in range(5) and job in range(6)
        assert 0x02000000<=addr<0x03000000 and insn in (0,1)
        raw.append((tick,core,frame,phase,job,'fetch' if insn else 'data',addr))
    assert raw and {r[1] for r in raw}=={0,1}
    out.append(raw)
def summarize(keep):
    a,b=(collections.Counter((r[1],r[5]) for r in data if keep(r)) for data in out)
    return {str(k):[a[k],b[k],b[k]-a[k],round((b[k]-a[k])*2400/2880,3)] for k in sorted(a.keys()|b.keys())}
def changed_lines(keep):
    a,b=(collections.Counter((r[1],r[5],r[6]&~63) for r in data if keep(r)) for data in out)
    return [[k[0],k[1],f"{k[2]:08x}",a[k],b[k]] for k in sorted(a.keys()|b.keys()) if a[k]!=b[k]]
for frame in (194560,194606,194816):
    f=lambda r:r[2]==frame
    k=lambda r:f(r) and r[3]<2
    print(json.dumps(dict(first_frame=frame,misses=summarize(f),before_808_publish=summarize(k),
      peer808=summarize(lambda r:k(r) and r[1]==1 and r[4]==1),changed_lines=changed_lines(k))))
print(json.dumps(dict(total=summarize(lambda r:True))))
