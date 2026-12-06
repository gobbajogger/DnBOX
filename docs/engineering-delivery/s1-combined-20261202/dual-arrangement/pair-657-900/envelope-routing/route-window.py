"""Report passive private BREAK progress within a stage-attributed callback."""
import argparse, ast, json
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('run',type=Path)
p.add_argument('edge',type=int)
a=p.parse_args()
d=[json.loads(x) for x in (a.run/'dma.jsonl').open()]
hz=d[0]['hz']
e={x['seq']:x for x in d if x['event']=='dma_edge'}
lo=e[a.edge-1]['scheduled_tick']
hi=e[a.edge+1]['scheduled_tick']
us=lambda x:round((x-lo)*1e6/hz,3)
ps={
 0x0200d0fa:'priv_entry',0x0200d15a:'decode_call',0x0200d15e:'decode_done',
 0x0200d17c:'shape_call',0x0200d180:'shape_done',
 0x0200d1b2:'early_call',0x0200d1b6:'early_done',
 0x0200d672:'bus_start',0x0200d6d8:'bus_done',
 0x0200d7ac:'peer_job_return',0x0200d7e0:'peer_terminal',
}
ps.update({c-0x3f8180:s for c,s in list(ps.items())})
ps[0x01c00f98]='mailbox_ack_pc'
st={'0x1c3b5f1':('job_next',0),'0x1c3b5f4':('peer_mask',1),
    '0x1c3b64d':('bass_B',5),'0x1c3b8f0':('arg',12),'0x1c3b8f4':('stage',13),
    '0x1c7c0f8':('last_us',15),'0x1c3b344':('mailbox_done',20)}
spans=[]; cur=None; called=False
with (a.run/'run.log').open() as f:
    for l in f:
        if l.startswith('dnbox-stage '):
            _, t, x, _, val=l.split(maxsplit=4)
            t=int(t)
            if not lo<=t<hi or called: continue
            x=hex(int(x,16))
            if x not in st: continue
            name,idx=st[x]
            vals=ast.literal_eval(val)
            assert len(vals)==26,(x,len(vals))
            v=vals[idx]
            if name=='arg':
                cur={'frames':v&255 or 256,'begin':us(t),'planner_job_costs':vals[21:26]}
                spans.append(cur)
            elif cur is not None:
                if name=='last_us':
                    called=True
                    cur[name]=v
                    assert sum(s['frames'] for s in spans)==512,spans
                elif name=='stage': cur['mix_'+str(v)]=us(t)
                elif name=='bass_B' and v: cur.setdefault('bass_B',us(t))
                elif name=='mailbox_done':
                    cur.setdefault('mailbox_done_records',[]).append((us(t),v,vals[18],hex(vals[19])))
                elif name=='peer_mask': cur['mask']=v
                elif name=='job_next': cur.setdefault('job_next',[]).append((us(t),v))
        elif l.startswith('dnbox-pc-mark '):
            _,t,core,pc=l.split()
            t=int(t)
            if lo<=t<hi and not called and cur:
                name=ps.get(int(pc,16),'pc_'+pc)
                cur.setdefault(name,[]).append((us(t),int(core)))
assert called and all('bus_start' in s and 'bus_done' in s for s in spans), spans
print(json.dumps(dict(edge=a.edge,origin_tick=lo,spans=spans),indent=2))
