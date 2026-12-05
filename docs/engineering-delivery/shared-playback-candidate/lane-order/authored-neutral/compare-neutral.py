from pathlib import Path
import hashlib,json,sys
d=Path(sys.argv[1])
order,wanted=sys.argv[2].split(':')
route=int(wanted)
assert order in ('35-38','38-35') and route in (7,11)
sel=9 if route==7 else 10
def load(s):
    name=f'{order}-{s}'
    p=d/name
    r=json.loads((d/f'{name}.json').read_text())
    stage=(d/f'{name}.stage').read_text().split()
    assert len(stage)==8 and stage[::2]==['loader','ctl','project','input']
    pbytes=(p/'pcm.raw').read_bytes()
    assert hashlib.sha256(pbytes).hexdigest()==r['pcm_sha256']
    h,*e,foot=map(json.loads,(p/'dma.jsonl').read_text().splitlines())
    rows=[x for x in e if x['event']=='dma_edge']
    assert len(rows)*2048==len(pbytes)
    return r,stage,pbytes,rows,h['hz']
a,ast,ap,ae,ah=load(sel)
b,bst,bp,be,bh=load(sel+4)
assert a['selected']==sel and b['selected']==sel+4
assert ast==bst and a['package_sha256']==b['package_sha256'] and a['flash_sha256']==b['flash_sha256']
assert a['midi']==b['midi'] and len(a['midi_observed_ms'])==len(b['midi_observed_ms'])==12
assert a['physical_presets']==b['physical_presets']==list(map(int,order.split('-')))
assert a['expected_mask']==b['expected_mask']==route and a['mode3_completed']==0<b['mode3_completed']
assert not a['prefix_enabled'] and b['prefix_enabled']
assert a['worker_alive'] and b['worker_alive'] and a['worker_gave_up']==b['worker_gave_up']==0
assert ah==bh
first=next((i for i,(x,y) in enumerate(zip(ap,bp)) if x!=y),None)
if first is None and len(ap)!=len(bp): first=min(len(ap),len(bp))
def diff_timing(rows, n, score, rate):
    if n is None or n>=len(rows): return None
    edge=rows[n]
    failed=score['active_edge_first_failed_tick']
    return dict(seq=edge['seq'],epoch=edge['epoch'],scheduled_tick=edge['scheduled_tick'],
      first_failed_seq=score['dma_first_failed_edge'],first_failed_tick=failed,
      ms_after_first_failure=None if failed is None else (edge['scheduled_tick']-failed)*1000/rate)
half=None if first is None else first//2048
same_cadence=all(x['seq']==y['seq'] and x['scheduled_tick']==y['scheduled_tick']
                 for x,y in zip(ae,be)) and len(ae)==len(be)
out=dict(order=order,route=route,sealed_package_sha256=a['package_sha256'],
    mode3_completed=[a['mode3_completed'],b['mode3_completed']],
    peak_us_before_after=[x['peak_us'] for x in (a,b)],
    dma_failed_before_after=[x['dma_failed_edge_count'] for x in (a,b)],
    first_differing_byte=first,first_differing_half=None if half is None else half+1,
    first_diff_off=None if half is None else diff_timing(ae,half,a,ah),
    first_diff_on=None if half is None else diff_timing(be,half,b,bh),
    pcm_same=first is None,same_physical_flip_cadence=same_cadence,
    runtime_note_dispatch_ms_exact=a['midi_observed_ms']==b['midi_observed_ms'],
    playback_cursor_application_witness=False,
    note_dispatch_ms_off=a['midi_observed_ms'],note_dispatch_ms_on=b['midi_observed_ms'],
    arm_delta_ticks=b['arm_tick']-a['arm_tick'],control=a,candidate=b)
print(json.dumps(out,indent=2))
