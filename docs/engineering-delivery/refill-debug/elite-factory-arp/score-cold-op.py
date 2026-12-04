import json, sys
from bisect import bisect_right
from collections import defaultdict
from pathlib import Path
from struct import unpack_from

def verify_and_score(v,lane):
    base=Path(f'cold-{v}-runs/observed-{lane}')
    run=Path(f'cold-{v}-op-runs/observed-{lane}')
    for f in ('pcm.raw','dma.jsonl','ram','flash.bin','run.fwsc','tape.txt'):
        assert (base/f).read_bytes()==(run/f).read_bytes(),(v,lane,f)
    symbols={}; text=[]
    for line in Path(f'cold-{v}-symbols.txt').read_text().splitlines():
        p=line.split()
        if len(p)==4:
            addr,size,t,name=p
            x,n=int(addr,16),int(size,16)
            symbols[name]=x
            if t.lower()=='t' and n:text.append((x,x+n,name))
        elif len(p)==3:symbols[p[-1]]=int(p[0],16)
    text.sort(); keys=[x[0] for x in text]
    rl,ll,rh=[symbols[x] for x in ('_s1_hot_start','_s1_hot_load','_s1_hot_limit')]
    assert unpack_from('<I',(run/'ram').read_bytes(),symbols['s1_hot_delta']-0x1c00000)[0]==(rl-ll)&0xffffffff
    original=(base/'run.log').read_text().splitlines()
    rows=(run/'run.log').read_text().splitlines()
    def action(r):return [l for l in r if l.startswith('dnbox-callback,')]
    assert action(original)==action(rows)
    totals={0:defaultdict(lambda:[0,0]),1:defaultdict(lambda:[0,0])}; seen=set()
    for line in rows:
        if not line.startswith('dnbox-heavy-op,'):continue
        _,c,pc,n,t=line.split(','); c,pc,n,t=int(c),int(pc,16),int(n),int(t)
        assert (c,pc) not in seen and n>0 and t>0
        seen.add((c,pc)); orig=pc-rl+ll if rl<=pc<rh else pc
        i=bisect_right(keys,orig)-1
        name=text[i][2] if i>=0 and orig<text[i][1] else 'unresolved'
        a=totals[c][name];a[0]+=n;a[1]+=t
    assert len(seen)>10000 and 'voice_run_generic' in totals[0] and 'voice_run_generic' in totals[1]
    return totals
for lane in (tuple(map(int,sys.argv[1:])) or (867,900)):
    a,b=(verify_and_score(v,lane) for v in (1,2))
    for core in (0,1):
        subset=['voice_run_generic','plat_cpu2_wait','s1c_render','eng_render_span']
        ordering=sorted(a[core].keys()|b[core].keys(),key=lambda n:-abs(b[core][n][1]-a[core][n][1]))
        compare=lambda n:[n,a[core][n][0],b[core][n][0],a[core][n][1],b[core][n][1],round((b[core][n][1]-a[core][n][1])/2880,3)]
        print(json.dumps(dict(lane=lane,core=core,base_ticks=sum(x[1] for x in a[core].values()),candidate_ticks=sum(x[1] for x in b[core].values()),focus=[compare(n) for n in subset],largest=[compare(n) for n in ordering[:20]])))
