import gzip, json, sys
from pathlib import Path
r=Path(__import__("os").environ.get("OUT",Path(__file__).parent))
dst={}
for c in sys.argv[1:]:
    a,b=[json.loads((r/f'{k}-{c}'/'score.json').read_text()) for k in ('fallback','observe')]
    for k in ('elf','package','nor_sha','project_regions','input','cadence','sent_rows','arm'):
        assert a[k]==b[k], (c,k,a[k],b[k])
    f,g=[set(s['dma']['failed_edges']) for s in (a,b)]
    def pcm(m): return gzip.decompress((r/f'{m}-{c}/run/dac.s16le.gz').read_bytes())
    x,y=pcm('fallback'),pcm('observe')
    assert len(x)==len(y)
    def dma(m): return {j['seq']:j for ln in gzip.decompress((r/f'{m}-{c}/run/dma.jsonl.gz').read_bytes()).splitlines() if (j:=json.loads(ln))['event']=='dma_edge'}
    u,v=dma('fallback'),dma('observe')
    start=min(g-f,default=None)
    out=dict(delta_us=b['peak_us']-a['peak_us'],fallback_peak_us=a['peak_us'],shortcut_peak_us=b['peak_us'],
    fallback_xrun=a['xrun'],shortcut_xrun=b['xrun'],fallback_guard=a['guard'],shortcut_guard=b['guard'],
    failed_fallback=len(f),failed_shortcut=len(g),new_failed=sorted(g-f),recovered=sorted(f-g),
    whole_pcm_equal=x==y, first_diff_pcm_half_ordinal=next((i//2048+1 for i in range(0,len(x),2048) if x[i:i+2048]!=y[i:i+2048]),None),
    both_witness_sha=[a['dma_sha'],b['dma_sha']], first_failure_detail={str(i):[u[i],v[i]] for i in range(start-1,start+3)} if start is not None else None,
    scores=dict(fallback=a,shortcut=b))
    dst[c]=out
print(json.dumps(dst,indent=2))
