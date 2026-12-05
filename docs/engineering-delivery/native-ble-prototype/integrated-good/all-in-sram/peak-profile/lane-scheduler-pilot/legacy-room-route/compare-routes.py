from pathlib import Path
import json,sys
d=Path(sys.argv[1])
out={}
common_package=set()
for pair in ('867-900','900-867'):
    a,b=[json.loads((d/f'{s}-{pair}.json').read_text()) for s in (1,2)]
    identity=[(d/f'{s}-{pair}.stage').read_text().split() for s in (1,2)]
    assert identity[0]==identity[1] and identity[0][3]!='e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'
    assert a['package_sha256']==b['package_sha256']
    assert a['midi']==b['midi'] and a['selector_tick']==b['selector_tick']
    assert a['boot_epochs']==b['boot_epochs'] and a['boot_edges']==b['boot_edges']
    common_package.add(a['package_sha256'])
    arm_delta=b['arm_tick']-a['arm_tick']
    dif={k:b[k]-a[k] for k in ('peak_us','dma_failed_edge_count','xruns','guard')}
    out[pair]={'808+A':a,'808+B':b,'delta_B_minus_A':dif,'dma_arm_delta':arm_delta,'pcm_identical':a['pcm_sha256']==b['pcm_sha256']}
    qa,qb=[(d/f'{s}-{pair}'/'pcm.raw').read_bytes() for s in (1,2)]
    assert len(qa)==len(qb) and len(qa)%2048==0
    diff_halves=[i//2048+1 for i in range(0,len(qa),2048) if qa[i:i+2048]!=qb[i:i+2048]]
    out[pair]['pcm_differing_halves']=diff_halves
    if diff_halves:
        edge_rows=[e for line in (d/f'1-{pair}'/'dma.jsonl').read_text().splitlines() if (e:=json.loads(line))['event']=='dma_edge']
        out[pair]['first_different_dac_half_edge_tick']=edge_rows[diff_halves[0]-1]['scheduled_tick']
        out[pair]['before_note_ons']=all(edge_rows[i-1]['scheduled_tick'] < 9100*2880000 for i in diff_halves)
    if arm_delta==0 and a['dma_scored_halves']==b['dma_scored_halves']:
        aa,bb=map(lambda x:set(x['failed_edges']),(a,b))
        out[pair]['physical_dma_edges_only']={'new':sorted(bb-aa),'recovered':sorted(aa-bb)}
assert len(common_package)==1
print(json.dumps(out,indent=2))
