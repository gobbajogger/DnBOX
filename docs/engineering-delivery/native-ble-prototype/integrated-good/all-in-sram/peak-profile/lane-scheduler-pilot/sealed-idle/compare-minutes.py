#!/usr/bin/env python3
"""Compare the two lane orders without treating equal dropout totals as equivalent outcomes."""
import argparse, json, pathlib
p=argparse.ArgumentParser()
p.add_argument('receipts',type=pathlib.Path)
p.add_argument('--require-release',action='store_true')
a=p.parse_args()
out={}
for order in ('867-900','900-867'):
    arms=[f'lane-{v}-{order}' for v in ('control','candidate')]
    control,candidate=(json.loads((a.receipts/(v+'.json')).read_text()) for v in arms)
    ci,oi=((a.receipts/(v+'.stage')).read_text().split() for v in arms)
    assert ci[:6:2]==oi[:6:2]==['loader','ctl','project']
    assert ci[:6]==oi[:6], 'loader/controller/project changed'
    assert len(control['bins'])==len(candidate['bins'])==4
    for v in (control,candidate):
        assert v['active_scored']==5170
        assert v['perf_ctl']=='337f4d00'
        assert v['artifacts']['tape.txt']=='76ad23e7a61bf438c0e39b177d47b533e961270308f8a65023850b928bf1b2be'
        assert not (v['epoch']['trace_gap'] or v['epoch']['prior_active_write'])
    for v,summary in zip(arms,(control,candidate)):
        ram=json.loads((a.receipts/(v+'-ram.json')).read_text())
        assert ram['package_sha256']==summary['artifacts']['run.fwsc']
        assert ram['pcm_sha256']==summary['artifacts']['pcm.raw']
        assert ram['ram_sha256']==summary['artifacts']['ram']
        assert ram['permanent_copy_bytes']==36932
    # Compare aggregate performance only. Neither arm's absolute physical edges substitute for musical alignment.
    delta={k:candidate[k]-control[k] for k in ('peak_us','active_failed','xruns','guard')}
    out[order]={
        'control':{k:control[k] for k in delta},
        'candidate':{k:candidate[k] for k in delta},
        'candidate_minus_control':delta,
        'per_bin_failed_delta':[b['failed']-c['failed'] for c,b in zip(control['bins'],candidate['bins'])],
        'dma_arm_delta_ticks':candidate['epoch']['tick']-control['epoch']['tick'],
        'strict_release':candidate['peak_us']<=10809 and candidate['active_failed']==candidate['xruns']==candidate['guard']==0 and candidate['dma']['dma_refill_verified'],
        'sound_parity_when_captured':candidate['artifacts']['pcm.raw']==control['artifacts']['pcm.raw'],
    }
print(json.dumps(out,indent=2))
if a.require_release and not all(x['strict_release'] for x in out.values()): raise SystemExit(1)
