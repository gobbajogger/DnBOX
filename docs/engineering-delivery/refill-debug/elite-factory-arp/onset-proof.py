#!/usr/bin/env python3
"""Bind the first real DMA miss to a lane-swapped matched ARP callback."""
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import json

root=Path(__file__).resolve().parent
p=run_path(str(root/'score-phase.py'))
a,_=p['score'](2)
b,_=p['score'](900)
assert (a['dma_failed_edge_count'],b['dma_failed_edge_count'])==(9,0)
assert (a['completed_callbacks'],b['completed_callbacks'])==(493,498)
s,e=(a['first_bad_callback'][k] for k in ('start','end'))
_,edges,rows=p['read'](root/'runs/observed-900')
ms,me=(next(row for row in rows if row[0]==r[0] and r[3]==row[3]) for r in (s,e))
assert s[10:12]==ms[10:12][::-1] and e[10:12]==me[10:12][::-1]
assert s[6:8]==ms[6:8]==(0,0) and e[6:8]==me[6:8]==(1,0)
assert s[9]<e[1] and ms[9]>me[1]
ma=next(edge for edge in edges if edge['scheduled_tick']==ms[9])
assert ma['seq']==a['dma_first_failed_edge']==340 and ma['covered_bytes']==4096
assert (e[4],me[4])==(12112,11444)
print(json.dumps({
    'parent_workload_firmware':'313404e9a8bc0fc3f62d8a0bd7da49c1cf2807d2',
    'callback_index':e[2],'drum_frame':e[3],'dma_edge':ma['seq'],
    'elapsed_render_us':[e[4],me[4]],
    'completion_slack_us':[(s[9]-e[1])/2880,(ms[9]-me[1])/2880],
    'guard_in_effect_at_start':[s[7],ms[7]],
    'guard_in_effect_at_end':[e[7],me[7]],
    'both_trigger_guard':[e[6],me[6]],
    'exact_observed_s1_lane_swap_start_end':True,
    'callback_count':[a['completed_callbacks'],b['completed_callbacks']],
    'observer_parity':['FWSC','NOR','PCM','DMA','terminal RAM','input tape'],
    'observer_log_sha256':{f:sha256((root/'runs'/f/'run.log').read_bytes()).hexdigest()
                           for f in ('observed-2','observed-900')},
    'start':[s,ms],'end':[e,me]}, indent=2))
