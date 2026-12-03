#!/usr/bin/env python3
"""Native state snapshots during dense overlay; not a qualification gate."""
import ast,bisect,gzip,json,re,struct,sys
from pathlib import Path
d=Path(sys.argv[1]); f=d/'run'
schema=json.loads((d/'schema.json').read_text()); names=[x['name'] for x in schema]
dma=[json.loads(l) for l in (f/'dma.jsonl').open()]
edges=[(x['observed_tick'],x['seq']) for x in dma if x['event']=='dma_edge']
times=[x[0] for x in edges]
assert dma[-1]['event']=='dma_end' and len(edges)==671
a=list();usb=[]
with gzip.open(f/'run.log.gz','rt') as trace:
    for l in trace:
        if l.startswith('dnbox-stage '):
            _,t,ad,e,v=l.split(maxsplit=4);val=ast.literal_eval(v)
            assert len(val)==len(names)
            z=dict(zip(names,val)); z.update(t=int(t),address=int(ad,16),edge=int(e))
            k=bisect.bisect_right(times,z['t'])-1
            assert k>=0
            z['physical_window_after_edge']=edges[k][1]
            a.append(z)
        elif re.match(r'\[\s*\d+ ms\] usb out: ',l):
            m=re.match(r'\[\s*(\d+) ms\] usb out: (.*)',l)
            b=''.join(m[2].split()).upper()
            if b.startswith(('99','9A','91','92')):usb.append([int(m[1]),b])
want=[(int(t),b) for t,b in (x.split(':') for x in (d/'tape.txt').read_text().strip().split(';'))]
actual={}
for u,b in usb: actual.setdefault(b,[]).append(u)
miss=[]
for t,b in want:
    if not actual.get(b):miss.append([t,b]);continue
    u=actual[b].pop(0)
    if not 0<=u-t<=85:miss.append([t,b,u])
def bits(z,keys,typ):return [k for k in keys if 0<z[typ+k]<0x80000000]
def active(z):
    for lane in (0,1):
        if sorted(z[f'v{lane}_{i}_root'] for i in range(6))!=[48,52,55,59,62,65] or not all(z[f'v{lane}_{i}_stage']==1 for i in range(6)):return False
    return True
kit909_live=['bd','sd','lt','mt','ht','rs','cp','ch','oh','cr','rd']
kit808_live=['bd','sd','lt','mt','ht','rs','cl','cp','ma','cb','cy','ch','oh']
win=[]
for lo,hi in ((4720,4785),(6600,6665)):
    sel=[z for z in a if lo*2880000<=z['t']<hi*2880000 and active(z)]
    assert len(sel)>3
    gr={};choices=[]
    for z in sel:
        for j in (0,1):
            cache=f'brk_v{j}_'
            if z[cache+'on'] and z[cache+'snap'] and (0<z[cache+'g']<0x7f800000):
                k=(z['physical_window_after_edge'],j,z[cache+'snap'])
                gr.setdefault(k,set()).add(z[cache+'pos'])
        if z['stage'] in (1,2,3,4):
            d9=bits(z,kit909_live,'909_')
            d8=bits(z,kit808_live,'808_')
            choices.append(dict(edge=z['physical_window_after_edge'],tick=z['t'],stage=z['stage'],
                active909=d9,active808=d8,armed_hit_marks909=[z[f'hit0_{i}'] for i in range(11)],
                armed_hit_marks808=[z[f'hit1_{i}'] for i in range(11)]))
    moves=[dict(after_physical_edge=k[0],voice=k[1],snapshot=hex(k[2]),positions=sorted(v)) for k,v in gr.items() if len(v)>1]
    candidates=[z for z in choices if any(w['after_physical_edge']==z['edge'] for w in moves)]
    chosen=max(candidates,key=lambda z:(len(z['active909'])+len(z['active808']),z['stage'])) if candidates else None
    win.append(dict(requested_ms=lo,snapshots=len(sel),max_observed_kit_state_at_same_break_window=chosen,
                    same_dma_window_break_cursor_changes=moves))
for burst in win:
    z=burst['max_observed_kit_state_at_same_break_window']
    for kit in ('909','808'):
        hit=z['armed_hit_marks'+kit] if z else []
        burst['distinct_hit_rows_updated_'+kit]=sum(burst['requested_ms']<=t<=burst['requested_ms']+65 for t in hit)
    burst['break_windows_with_cursor_progress']=len(burst['same_dma_window_break_cursor_changes'])
out=dict(checked_native_snapshot_columns=len(schema),
    scope='active states and cursor progression, not per-voice PCM; only loaded fixture BREAK',bursts=win,
    usb_source_log_retained=bool(usb),expected_overlay_input_messages=len(want))
if usb:
    out.update(enqueued=len(usb),miss=miss,unexpected=[b for b,v in actual.items() if v])
print(json.dumps(out,indent=2))
