"""Pin stage-proven callback intervals in the exact Pro paired-stage observer trace."""
import argparse
import ast
import bisect
import gzip
import json
from pathlib import Path

ROOTS=(48,52,55,59,62,65)
OWNER_BASES=(0x01c61e88,0x01c63368)
VOICE_ADDR={p+i*184+o for p in OWNER_BASES for i in range(6) for o in (940,941)}
def full(voices):
    return len(voices)==24 and all(
        sorted(v[::2])==list(ROOTS) and all(x==1 for x in v[1::2])
        for v in (voices[:12],voices[12:]))

def choose(obs,dma,failed,max_open_ticks=80*2880):
    physical=[a[2] for a in dma]
    cur=None
    prev=None
    windows=[]
    for row in obs:
        tick=row['tick']
        marker=row['marker']
        if marker=='open':
            # Unexpected nested start invalidates both observations, never merge.
            if cur is not None:
                cur=None
                continue
            prev=None
            cur=dict(open=row,stretches=[],changed=False)
        elif marker=='close':
            if cur is None:continue
            op=cur['open']; sp=cur['stretches']; changed=cur['changed'];cur=None
            i=bisect.bisect_right(physical,op['tick'])-1
            if (changed or not sp or sum(s['n'] for s in sp)!=512 or
                  row['half']!=op['half']+1 or row['xruns']!=op['xruns'] or
                  not all(s['half']==op['half'] and full(s['voices']) for s in sp)
                  or not 0<=i<len(dma)-1 or op['tick']-physical[i]>max_open_ticks):
                continue
            if any(a['logical']+a['n']!=b['logical'] for a,b in zip(sp,sp[1:])):continue
            edge,deadline,observed=dma[i+1]
            prev=dict(start_tick=op['tick'],close_tick=tick,deadline_tick=deadline,
                      observed_deadline_tick=observed,deadline_edge=edge,
                      frames=512,stretch_frames=[s['n'] for s in sp],
                      guard_delta=row['guard']-op['guard'],post_close_xrun=False,
                      xrun_counter=row['xruns'])
            windows.append(prev)
        elif marker=='xrun' and cur is None and prev is not None:
            xp=row['xruns']-prev['xrun_counter']
            if xp!=1:prev['ambiguous_counter']=True
            else:prev['post_close_xrun']=True
        elif cur is not None:
            if marker=='stage0':cur['stretches'].append(row)
            elif marker in ('voice-write','xrun'):
                # Any root/stage mutation inside a rendered stretch is not
                # this sustained held cohort, even if endpoints agree.
                cur['changed']=True
    a=[x for x in windows if x['deadline_edge'] in failed and x['close_tick']>x['deadline_tick']
           and x['post_close_xrun'] and not x.get('ambiguous_counter')]
    if not a:raise ValueError("no comparable fully active observed failed callback")
    worst=max(a,key=lambda x:x["close_tick"]-x["deadline_tick"])
    b=[x for x in windows if x['deadline_edge'] not in failed and x['close_tick']<=x['deadline_tick']
           and not x['post_close_xrun'] and not x.get('ambiguous_counter')
           and x['guard_delta']==worst['guard_delta']==0 and x['stretch_frames']==worst['stretch_frames']]
    near=min(b,key=lambda x:abs(x["deadline_edge"]-worst["deadline_edge"])) if b else None
    return {"failed":worst,"healthy":near,"healthy_missing":near is None,
            "meaning":"Same pinned image and unchanged voices for all 512 frames, exact scheduled and observed physical edge. Matching stretch geometry is a comparison control, not proof of identical DSP operands."}

def observations(lines):
    for line in lines:
        if not line.startswith("dnbox-stage "):continue
        _,tick,addr,_,data=line.split(maxsplit=4)
        v=ast.literal_eval(data);addr=int(addr,16)
        if len(v)!=42:raise ValueError("wrong opcode-observer stage geometry")
        row=dict(tick=int(tick),half=v[1],xruns=v[5],guard=v[9])
        if addr==0x01c7c0e8:
            row['marker']='open' if v[0]==1 else 'close'
        elif addr==0x01c3b6f8:row['marker']='xrun'
        elif addr in VOICE_ADDR:row['marker']='voice-write'
        elif addr==0x01c3b8f4 and v[2]==0:
            row.update(marker='stage0',n=(v[3]&255) or 256,logical=v[4],voices=tuple(v[18:42]))
        else:continue
        yield row

def main():
    p=argparse.ArgumentParser()
    for x in ('log','dma','known_failed'):p.add_argument(x,type=Path)
    a=p.parse_args()
    op=gzip.open if a.log.suffix=='.gz' else open
    with op(a.log,'rt') as f:
        dma=[(x['seq'],x['scheduled_tick'],x['observed_tick']) for l in a.dma.open() if (x:=json.loads(l))['event']=='dma_edge']
        print(json.dumps(choose(observations(f),dma,set(json.loads(a.known_failed.read_text()))),indent=2))
if __name__=='__main__':main()
