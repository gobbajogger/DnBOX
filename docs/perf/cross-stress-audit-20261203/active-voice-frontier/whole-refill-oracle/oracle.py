"""Offline upper-bound oracle for unlike Synth One dry voice credit. No emulator."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import sys
import struct

SPAN={348:(184,72,256),400:(20,236,256)}
JOB={348:(1501,1503,1505),400:(1763,1764,1766)}
WAIT,JOIN,RM,RMEND,RENDER,ACK=['0200a07c','0200a0c6','0200bbea','0200c2ee','0200a240','01c00f9e']
B=(0x01c75a00,0x01c75e00)
HZ=2880
TARGET=760*HZ

def need(ok,why):
    if not ok: raise ValueError(why)

def one(xs,pred,label):
    yes=[x for x in xs if pred(x)]
    need(len(yes)==1,f'missing/duplicate {label}')
    return yes[0]

def union(x):
    total=end=0
    for l,h in sorted(x):
        if h>max(l,end):
            total+=h-max(l,end)
            end=h
    return total

def dry_bound(start,end,rooms):
    """Optimistic elapsed cap; subtract only certainly enclosed Room time."""
    bound=max(0,end[1]-start[0])
    certain=union((max(start[1],r[1]),min(end[0],r[2])) for r in rooms)
    return max(0,bound-certain),certain

def ordered_terms(terms,start=0.0):
    """Reference binary32 accumulation order, not the native denormal model."""
    f32=lambda x:struct.unpack('<f',struct.pack('<f',x))[0]
    acc=f32(start)
    for x in terms: acc=f32(acc+f32(x))
    return acc

def constrain(events):
    for c in (0,1):
        rows=[x for x in events if x['core']==c]
        l=0;h=1<<64
        for x in rows:
            l=max(l,x['lo']);x['lo']=l
        for x in rows[::-1]:
            h=min(h,x['hi']);x['hi']=h
            need(x['lo']<=x['hi'],'same-core timing contradicts order')

def b(x): return x['lo'],x['hi']

def parse(path,half):
    ev=[]; stage3=[]; report=hashlib.sha256()
    with gzip.open(path,'rb') as f:
        for i,raw in enumerate(f):
            report.update(raw)
            if raw.startswith(b'dnbox-room2,'):
                a=raw.decode().strip().split(',')
                need(len(a)==19,'ROOM2 row format')
                if int(a[6])!=half:continue
                t,c,l,h=map(int,a[1:5]); j,d,bad=map(int,a[7:10])
                owner,pl,pr=map(lambda x:int(x,16),a[12:15]); first,n=map(int,a[15:17])
                ev.append(dict(seq=i,t=t,core=c,lo=t+l,hi=t+h,pc=a[5],job=j,done=d,
                     owner=owner,pl=pl,pr=pr,first=first,n=n,bad=bad,caller=a[18]))
            elif half==400 and raw.startswith(b'dnbox-e484-b-dry,'):
                a=raw.decode().strip().split(',')
                t,c,l,h=map(int,a[1:5]);j,d=map(int,a[7:9])
                ev.append(dict(seq=i,t=t,core=c,lo=t+l,hi=t+h,pc='dry',
                    job=j,done=d,ch=(a[6]=='0200b85e'),index=int(a[11])))
            elif half==400 and raw.startswith(b'dnbox-stage '):
                _,t,addr,_,v=raw.decode().split(maxsplit=4)
                if addr=='1c3b8f4' and json.loads(v)[1:3]==[400,3]:
                    stage3.append(int(t))
    need(ev and all(x['lo']<=x['hi'] for x in ev),'missing or invalid callback trace')
    constrain(ev)
    return ev,stage3,report.hexdigest()

def rooms(rows,owner,n):
    pairs=[]; prev=None; length=0
    for x in rows:
        if x['core']!=1:continue
        if x['pc']==RM:
            need(prev is None and x['owner']==owner and x['first']==length and x['n']>0
                 and (x['pl'],x['pr'])==(B[0]+4*length,B[1]+4*length),
                 'Room ownership or coverage mismatch')
            length+=x['n'];prev=x
        elif x['pc']==RMEND:
            need(prev is not None,'unmatched Room exit')
            pairs.append((prev['lo'],prev['hi'],x['lo'],x['hi']))
            prev=None
    need(prev is None and length==n,'incomplete Room range')
    return pairs

def score(path,half):
    ev,stage3,digest=parse(path,half)
    spans=[]
    for idx,(job,n) in enumerate(zip(JOB[half],SPAN[half],strict=True)):
        rows=[x for x in ev if x['job']==job]
        render=one(rows,lambda x:x['pc']==RENDER and x['core']==1 and (x['pl'],x['pr'])==B,'B entry')
        w=one(rows,lambda x:x['pc']==WAIT and x['core']==0 and x['done']==job-1,'C0 wait')
        a=one(rows,lambda x:x['pc']==ACK and x['core']==1 and x['done']==job,'C1 ACK')
        j=one(rows,lambda x:x['pc']==JOIN and x['core']==0 and x['done']==job,'C0 joined')
        need(render['n']==n and render['seq']<a['seq']<j['seq'] and w['seq']<a['seq']
             and not any(x['bad'] for x in (render,w,a,j)),'invalid mailbox brackets')
        rr=rooms(rows,render['owner'],n)
        if half==400:
            dry=[x for x in rows if x['pc']=='dry']
            need([(x['index'],x['ch']) for x in dry]==[(i,c) for i in range(n) for c in (False,True)],
                 'missing or unordered raw B dry sample')
            end=b(dry[-1])
            certain=sum(x['ch'] and x['hi']<w['lo'] for x in dry)
            possible=sum(x['ch'] and x['lo']<=w['hi'] for x in dry)
        else:
            # The last observed Room callee begins after final chunk source
            # preparation. It is an upper bound on final dry write, not its time.
            end=rr[-1][:2]
            certain=possible=None
        waitcap=max(0,min(j['hi'],a['hi'])-w['lo'])
        cap,sub=dry_bound(b(w),end,rr)
        cap=min(waitcap,cap)
        before=None; early=None
        if half==400:
            need(len(stage3)==3 and stage3[idx]<=w['lo'],'incomplete matching A release')
            before=w['lo']-stage3[idx]
            early=dry_bound((stage3[idx],stage3[idx]),end,rr)[0]
        a_return=None
        early_return=None
        if half==348:
            ar=one(rows,lambda x:x['pc']=='0200b98c' and x['core']==0,'A backend return')
            need(ar['hi']<=w['lo'],'A return not before C0 wait')
            a_return=w['lo']-ar['hi']
            early_return=dry_bound(b(ar),end,rr)[0]
        source=dry_bound(b(render),end,rr)[0]
        spans.append(dict(job=job,frames=n,strict_certified_extra_capacity_ticks=0,
            ready_before_wait_lower=certain,ready_before_wait_upper=possible,
            after_wait_join_wall_upper=waitcap,
            after_wait_non_room_dry_elapsed_upper=cap,
            room_certainly_subtracted_from_dry_domain=sub,
            stage3_to_wait_baseline_busy_unknown=before,
            speculative_cap_if_stage3_to_wait_were_free=early,
            a_backend_return_to_wait_busy_unknown=a_return,
            speculative_cap_if_a_return_to_wait_were_free=early_return,
            gross_entire_non_room_dry_elapsed_cap=source))
    elapsed=sum(x['after_wait_non_room_dry_elapsed_upper'] for x in spans)
    return dict(half=half,raw_log_sha256=digest,spans=spans,
        proven_gain_lower_us=0,
        late_only_optimistic_upper_us=elapsed/HZ,
        late_only_threshold_760='excluded' if elapsed<TARGET else 'unresolved',
        early_redistribution='unresolved: no exclusive per-voice durations, exact control operands or measured earlier idle and destination charge',
        earlier_capacity_disclaimer='stage3→wait is not proven free; non-Room includes Delay and state work; do not sum parallel lanes')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--local',type=Path,required=True)
    p.add_argument('--older',type=Path,required=True)
    a=p.parse_args()
    attached=(a.local/'events.gz')
    meta=json.loads((a.local/'intervals.json').read_text())
    need(hashlib.sha256(attached.read_bytes()).hexdigest()==meta['events_sha256'],'e484 compressed log pin mismatch')
    witness=json.loads((a.local/'verified.json').read_text())
    need(witness['elf']=='a7af6352fb77f064e83edb283b4e2efb4df67c87b59a97f49e20f867f017a01a'
         and witness['digests']==dict(pcm='379f955480ff5b6776ecc9a7d4ad1667f69798f58ef48a8f84b6802ba0ab3ca6',
         ram='df537a5aca6afde3fd191d53397a528e8eb3bbe7323e5c7215a527fdbba361cc',
         flash='4a4861ea4705140844b4fc4fc5d09a78a92e079fb9e3960a3c9e236b60e97537',
         dma='0ac291221e9b1b9f5f37730cd2c2eef99427eacb30824fdd72076c0c90f5d880'),
         'e484 four-artifact and ELF witnesses mismatch')
    new=score(attached,400);old=score(a.older,348)
    need(old['raw_log_sha256']=='8ffc1f4b935730608fc55ca1418fdadc49163a6d697315df7fe34e0e1ba2f432',
         '#657+#900 raw log pin mismatch')
    print(json.dumps(dict(clock_ticks_per_us=HZ,threshold_us=760,
        e484_p656_627=new,half348_p657_900=old),indent=2))

if __name__=='__main__':
    try: main()
    except (ValueError,KeyError,TypeError,OSError) as e:
        print(f'cannot score: {e}',file=sys.stderr);sys.exit(1)
