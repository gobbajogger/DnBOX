import json
from pathlib import Path
from collections import defaultdict
from statistics import median
s=Path(__import__("os").environ.get("STAGE_TRACE_ROOT",Path(__file__).parent))
b=json.loads((s.parent/'compare-hard.json').read_text())['hard']
p=33423360
arm=b['scores']['fallback']['arm']-p
new=set(b['new_failed'])
import gzip
def t(tick,ref):return round((tick-ref)/2880,2)
def model(m):
    ctrl='shortcut' if m=='observe' else m
    d=s/f'{m}-hard/run'
    dm={j['seq']:j for l in gzip.decompress((d/'dma.jsonl.gz').read_bytes()).splitlines() if (j:=json.loads(l))['event']=='dma_edge'}
    ret=defaultdict(list)
    for l in (d/'run.log').read_text().splitlines():
        if not l.startswith('dnbox-e410,'): continue
        _,ts,core,spent,k,addr,v,*names=l.split(',')
        t=int(ts); h={key:int(v) for key,v in (e.split('=') for e in names)}
        if k=='w':
            key={'01c3b8f4':f'stage{v}','01c7c0dc':'inc','01c7c0e8':f'active{v}','01c3b5f4':'mask','01c3b6f8':'xrun'}.get(addr)
        else:
            key={'0206a940':'irq','0200cad8':'emit','0200a1b0':f's1-c{core}'}.get(addr)
        if key: ret[h['h']].append((key,t,int(core),int(spent),(h['j']&255) or 256,(h['j']>>20)&255,int(v) if key=='mask' else h['m'],h['g'],h['x']))
    return dm,ret
a,ar=model('fallback'); c,cr=model('observe')
def summarize(d,edge):
    start=arm+(edge-1)*p; end=start+p
    opens=[(h,es) for h,es in d.items() if any(n in ('irq','active1') and start<=x<end for n,x,*_ in es)]
    if not opens: return []
    out=[]
    for h,es in opens:
        st=[(t(x,start),n,msk) for k,x,core,spent,n,o,msk,g,xr in es if k=='stage0']
        mm=[msk for k,x,core,spent,n,o,msk,g,xr in es if k=='mask']
        emit=[t(x,start) for k,x,*_ in es if k=='emit']
        close=[t(x,start) for k,x,*_ in es if k=='inc']
        st4=[t(x,start) for k,x,*_ in es if k=='stage4']
        out.append(dict(h=h,x=es[0][-1],g=es[0][-2],open=[t(x,start) for k,x,*_ in es if k=='active1'],stretches=st,chosen_masks=mm,publish_B=st4,emit=emit,close=close))
    return out
rows={}
for e in sorted(new):
    x,y=a[e],c[e]
    rows[e]=dict(fallback_bytes=x['covered_bytes'],shortcut_bytes=y['covered_bytes'],shortcut_active_write=y['retired_active_write'],fallback=summarize(ar,e),shortcut=summarize(cr,e))
print(json.dumps(rows,indent=2))
