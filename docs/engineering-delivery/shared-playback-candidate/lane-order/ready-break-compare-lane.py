from pathlib import Path
import json,re,sys
d=Path(sys.argv[1])
out={}
for order,off,on,mask in [('867-900',2,14,'10'),('900-867',1,13,'6')]:
    a,b=[json.loads((d/f'{s}-{order}.json').read_text()) for s in (off,on)]
    assert a['package_sha256']==b['package_sha256']
    assert a['midi']==b['midi'] and a['boot_epochs']==b['boot_epochs'] and a['boot_edges']==b['boot_edges']
    assert a['arm_tick']==b['arm_tick'] and a['selector_tick']==b['selector_tick']
    assert a['diag_admissions']==0 and b['diag_admissions']>0 and a['diag_failures']==b['diag_failures']==0
    assert a['route_counts'].keys()==b['route_counts'].keys()=={mask}
    ax,bx=map(lambda x:set(x['failed_edges']),(a,b))
    pa,pb=[(d/f'{s}-{order}'/'pcm.raw').read_bytes() for s in (off,on)]
    assert len(pa)==len(pb) and len(pa)%2048==0
    first=next((i//2048+1 for i in range(0,len(pa),2048) if pa[i:i+2048]!=pb[i:i+2048]),None)
    out[order]=dict(control=a,candidate=b,first_pcm_difference=first,physical_miss_new=sorted(bx-ax),physical_miss_recovered=sorted(ax-bx))
gap0=abs(out['867-900']['control']['peak_us']-out['900-867']['control']['peak_us'])
gap1=abs(out['867-900']['candidate']['peak_us']-out['900-867']['candidate']['peak_us'])
print(json.dumps(dict(placements=out,peak_gap_us_control=gap0,peak_gap_us_candidate=gap1),indent=2))
