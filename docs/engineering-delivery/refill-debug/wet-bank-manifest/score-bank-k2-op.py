"""Attribution in the corrected strict emulator; never sum peer charges as wall time."""
from bisect import bisect_right
from collections import defaultdict
from pathlib import Path
from struct import unpack_from
import hashlib,json,subprocess,sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'src/tools'))
import add_ctl
def controller_range(staged_fwsc):
    blob=add_ctl.controller_of(add_ctl.logical_of(staged_fwsc.read_bytes())[1])
    assert hashlib.sha256(blob).hexdigest()=='a334208b51f62bc7231ebb76a6de0dfa260033d7f7316e5b92053c540bc1d984'
    assert add_ctl.ctl_problem(blob) is None
    declared,=unpack_from('<I',blob,12)
    return add_ctl.XIP+add_ctl.HDR_SIZE,add_ctl.XIP+declared
def score(arm,p,q):
    if arm=='stock':
        plain=root/f'bank-strict-peer-rebuilt-order-stage-pro-{p}-{q}'
        probe=root/f'bank-strict-peer-rebuilt-order-op-pro-{p}-{q}'
    else:
        plain=root/f'bank-strict-peer-rebuilt-k2-pro-{p}-{q}'
        probe=root/f'bank-strict-peer-rebuilt-k2-op-pro-{p}-{q}'
    for file in ('run.fwsc','flash.bin','tape.txt'):
        assert (plain/file).read_bytes()==(probe/file).read_bytes(),(arm,file)
    ctl_lo,ctl_hi=controller_range(probe/'run.fwsc')
    ptext=(plain/'run.log').read_text().splitlines()
    text=(probe/'run.log').read_text().splitlines()
    def callbacks(rows): return [r for r in rows if r.startswith('dnbox-callback,')]
    short,full=callbacks(text),callbacks(ptext)
    exact_rows=next((i for i,(a,b) in enumerate(zip(short,full)) if a!=b),len(short))
    assert exact_rows>=735,(arm,exact_rows)
    more=(probe/'pcm.raw').read_bytes()
    assert len(more)%2048==0 and more==(plain/'pcm.raw').read_bytes()[:len(more)]
    dms=[[json.loads(x) for x in (d/'dma.jsonl').read_text().splitlines()] for d in (probe,plain)]
    assert 15840000000<=dms[0][-1]['tick']<15842880000 and len(dms[0])-3==len(more)//2048
    exact_edges=next((i for i,(a,b) in enumerate(zip(dms[0][:-1],dms[1])) if a!=b),len(dms[0])-1)-2
    assert exact_edges>=372,(arm,exact_edges)
    e=root/('stock-pro/smk37/x0x.elf' if arm=='stock' else 'bank-k2-pro/smk37/x0x.elf')
    table=[]
    symbols={}
    for line in subprocess.check_output(['readelf','-Ws',e],text=True).splitlines():
        p=line.split()
        if len(p)!=8 or not p[0].endswith(':') or not p[0][:-1].isdigit():continue
        loc,n=int(p[1],16),int(p[2],0)
        symbols[p[7]]=loc
        if p[3]=='FUNC' and n:table.append((loc,loc+n,p[7]))
    table.sort();starts=[a for a,_,_ in table]
    rlo,lla,rhi=(symbols[k] for k in ('_s1_hot_start','_s1_hot_load','_s1_hot_limit'))
    delta,=unpack_from('<I',(probe/'ram').read_bytes(),symbols['s1_hot_delta']-0x01c00000)
    assert delta==(rlo-lla)&0xffffffff
    kernel=[defaultdict(lambda:[0,0]) for _ in range(2)]
    seen=set()
    for row in text:
        if not row.startswith('dnbox-heavy-op,'):continue
        _,c,addr,n,t=row.split(',')
        c,addr,n,t=int(c),int(addr,16),int(n),int(t)
        assert (c,addr) not in seen and n>0 and t>0
        seen.add((c,addr))
        pc=addr-rlo+lla if rlo<=addr<rhi else addr
        i=bisect_right(starts,pc)-1
        name=table[i][2] if i>=0 and pc<table[i][1] else 'unresolved'
        if name=='unresolved' and ctl_lo<=addr<ctl_hi:
            name='pinned_controller_xip'
        rec=kernel[c][name];rec[0]+=n;rec[1]+=t
    assert len(seen)>7500 and all('voice_run_generic' in c for c in kernel)
    stats=[defaultdict(int),defaultdict(int)]
    for row in text:
        if row.startswith('dnbox-xip-miss,'):
            _,tick,c,frame,stage,job,instruction,addr=row.split(',')
            lo,hi={"stock":(13113463580,13146864413),"fused":(13113453323,13146890905)}[arm]
            assert lo<=int(tick)<hi and int(frame) in (165888,166144,166382,166400) and int(c) in (0,1) and instruction in ("0","1")
            stats[int(c)]['instruction' if int(instruction) else 'data']+=1
    return kernel,(len(more)//2048,exact_rows,exact_edges)

for p,q in [(891,317),(317,891)]:
    (a,axs),(b,bxs)=score('stock',p,q),score('k2',p,q)
    for core,(x,y) in enumerate(zip(a,b,strict=True)):
        def entry(k):return dict(function=k,base=x[k],candidate=y[k],delta_ticks=y[k][1]-x[k][1],delta_us=round((y[k][1]-x[k][1])/2880,3))
        focus=['shape_morph','voice_run_generic','plat_cpu2_wait','s1c_render','run_job','d8_render','pinned_controller_xip']
        changes=sorted(x.keys()|y.keys(),key=lambda k:(-abs(y[k][1]-x[k][1]),k))
        print(json.dumps(dict(order=[p,q],core=core,scope_prefix=[axs,bxs],
            selected=[entry(k) for k in focus],largest_changes=[entry(k) for k in changes[:15]])))
