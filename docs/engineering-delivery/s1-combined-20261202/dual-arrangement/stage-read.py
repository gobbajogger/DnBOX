"""Summarize exact guest scheduler stores around the first failed DMA edges."""
from pathlib import Path
import ast,json,sys

syms = {}
for line in Path('stage-symbols.txt').read_text().splitlines():
    addr,size,_,name = line.split()
    syms[int(addr,16)] = name
fields = list(syms.values())
selection = ('eng_c1_mask','eng_stage','eng_c1_next','eng_808_body','eng_job_arg','audio_xruns','eng_c1_waited','eng_fx_done','eng_fx_n')
for scene in sys.argv[1:]:
    root=Path(scene)
    trace=[]
    for line in (root/'run.log').read_text().splitlines():
        if line.startswith('dnbox-stage '):
            _,tick,addr,seq,values=line.split(None,4)
            trace.append((int(tick),int(addr,16),int(seq),dict(zip(fields,ast.literal_eval(values)))))
    diag=[json.loads(line) for line in (root/'dma.jsonl').read_text().splitlines()]
    hz=diag[0]['hz']
    bad=[e for e in diag if e['event']=='dma_edge' and not e['priming']
        and (e.get('covered_bytes')!=4096 or e.get('retired_active_write') or e.get('active_write') or e.get('trace_gap'))]
    print(scene, 'first failed flips')
    for e in bad[:4]:
        tick=e['scheduled_tick']
        print('edge', e['seq'], round(tick/hz*1000,3),'ms',e['covered_bytes'], 'bytes; previous and next stage stores')
        for t,a,s,v in trace:
            if abs(t-tick)>0.0040*hz:
                continue
            if a and syms.get(a) not in selection:
                continue
            info=' '.join(f'{name[4:] if name.startswith("eng_") else name}={v[name]}' for name in selection if name in v)
            print(f'{1000*(t-tick)/hz:+8.3f} ms {syms.get(a,"edge")} {s or ""} {info}')
