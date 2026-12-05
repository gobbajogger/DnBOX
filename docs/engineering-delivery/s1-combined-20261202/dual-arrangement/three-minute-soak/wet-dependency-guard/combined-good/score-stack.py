#!/usr/bin/env python3
from pathlib import Path
import json,subprocess,sys
d=Path(__file__).resolve().parent
result={}
for order in ('867-900','900-867'):
    a={m:json.loads(subprocess.run([sys.executable,'-B',str(d/'compare-opt.py'),order,m],check=True,capture_output=True,text=True).stdout)
       for m in ('osc','wet','both')}
    b=a['both']['base']
    if not all(m['base']==b for m in a.values()):raise ValueError('Different controls')
    variants={m:sorted(set(x['new_failed_edges'])) for m,x in a.items()}
    summarize=lambda x:[x['peak_us'],x['dma_failed_edge_count'],x['xruns'],x['guard']]
    gain=lambda m:b['peak_us']-a[m]['opt']['peak_us']
    result[order]={'stock':summarize(b), 'oscillator':summarize(a['osc']['opt']), 'effects':summarize(a['wet']['opt']),
                   'stacked':summarize(a['both']['opt']), 'stacked_vs_osc_peak_us_saved':gain('both')-gain('osc'),
                   'stacked_vs_stock_peak_us_saved':gain('both'),
                   'peak_interaction_us':gain('both')-gain('osc')-gain('wet'),
                   'pcm_exact_vs_stock':{m:x['pcm_equal'] for m,x in a.items()},
                   'arm_shift_ticks_vs_stock':{m:x['dma_arm_delta_ticks'] for m,x in a.items()},
                   'new_failures_vs_stock':variants,
                   'candidate_verifies_deadline':a['both']['opt']['peak_us']<=10809 and all(v==0 for v in summarize(a['both']['opt'])[1:])}
print(json.dumps(result,indent=2))
