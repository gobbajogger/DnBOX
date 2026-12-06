#!/usr/bin/env python3
"""Join C1 instruction boundaries to passive per-span publications."""
import ast
import bisect
import hashlib
import json
import sys
from pathlib import Path

def score(root, words):
    obs = root / 'pcobserve-0-8500'
    old = root / 'witness-0-8500'
    causal = root / 'causal-0-8500'
    proofs = {}
    for name in ('dac.s16le', 'dma.jsonl', 'ram.bin', 'flash.bin'):
        a = (obs / name).read_bytes()
        assert a == (old / name).read_bytes() == (causal / name).read_bytes(), name
        proofs[name] = hashlib.sha256(a).hexdigest()
    keys = [w.split()[0] for w in words.read_text().splitlines()]
    addresses = {int(s.split(':')[0],16): k for k,s in map(str.split,words.read_text().splitlines())}
    marks, spans = [], []
    for ln in (causal / 'run.log').open():
        if not ln.startswith('dnbox-stage '):
            continue
        _, t, addr, _, values = ln.split(maxsplit=4)
        k = addresses.get(int(addr,16))
        if k not in ('eng_job_arg','eng_stage','eng_c1_mask'):
            continue
        d = dict(zip(keys,ast.literal_eval(values),strict=True))
        t = int(t)
        if k == 'eng_job_arg':
            spans.append({'begin':t,'arg':d[k],'stage':{}})
        elif spans and k == 'eng_stage':
            spans[-1]['stage'].setdefault(d[k], []).append(t)
        elif spans:
            spans[-1]['mask'] = d[k]
    starts = [s['begin'] for s in spans]
    data = [json.loads(l) for l in (obs/'dma.jsonl').open()]
    hz = data[0]['hz']
    edges = [(e['scheduled_tick'],e['seq']) for e in data if e['event']=='dma_edge']
    edge_ticks = [t for t,_ in edges]
    for ln in (obs/'run.log').open():
        if not ln.startswith('dnbox-c1-pc,'):
            continue
        _,t,spent,pc,mask,split,arg,stage,reloc = ln.rstrip().split(',')
        t,spent,mask,split,arg,stage,reloc = map(int,(t,spent,mask,split,arg,stage,reloc))
        assert not reloc
        i = bisect.bisect_right(starts,t)-1
        s = spans[i]
        assert s['arg']==arg, (ln,s)
        e = dict(tick=t,local=spent,pc=pc,stage=stage,mask=mask,split=split)
        s.setdefault('marks',[]).append(e)
        marks.append(e)
    assert marks
    rows = []
    for s in spans:
        ev=s.get('marks',[])
        if not ev: continue
        bypc={}
        for e in ev:
            assert e['pc'] not in bypc, (s,ev)
            bypc[e['pc']]=e
        before,after,bass,done=(bypc.get(p) for p in ('0200d01a','0200d01e','0200cd42','0200cd46'))
        # Boundary clipping may split a single job.
        seq=edges[bisect.bisect_left(edge_ticks,s['begin'])][1]
        row={'next_edge':seq,'frames':s['arg']&255 or 256,'offset':s['arg']>>20,'pcs':list(bypc)}
        mask=ev[0]['mask']
        row['mask']=mask
        row['split']=ev[0]['split']
        row['before_stage']=before and before['stage']
        if before and after:
            assert before['tick'] <= after['tick'], s
            if bass:
                assert bass['stage']>=2 and after['stage']>=1 and after['tick'] <= bass['tick'], s
            row['wait_clock_us']=round((after['tick']-before['tick'])*1e6/hz,3)
            row['stage1_delta_us']= [round((t-before['tick'])*1e6/hz,3) for t in s['stage'].get(1,[])]
        rows.append(row)
    return {'configuration':root.name,'clock_hz':hz,'equal_sha256':proofs,'mark_count':len(marks),'spans':rows}

if __name__=='__main__':
    print(json.dumps(score(Path(sys.argv[1]),Path(sys.argv[2])),indent=2))
