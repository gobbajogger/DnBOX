"""Verify and summarize a bounded passive mailbox/controller observer."""
import argparse
import collections
import hashlib
import json
from pathlib import Path

WINDOW = (38740000000, 38910000000)
KINDS = {
    'publish': (0, 0),
    'wait-enter': (0, 0x0200a050),
    'wait-ok': (0, 0x0200a09c),
    'wait-fault': (0, 0x0200a098),
    'jobs-enter': (1, 0x0200d7a0),
    'fx-enter': (1, 0x0200d720),
    'ack': (1, 0x01c00f98),
}
def parse(log):
    events, buckets, footer = [], [], None
    for row in log.splitlines():
        fields = row.split(',')
        if fields[0] == 'dnbox-late-wait-window':
            assert footer is None
            footer = list(map(int, fields[1:]))
        elif fields[0] == 'dnbox-late-wait-event':
            (_, tick, kind, core, irq, pc, job, done, target, serial,
             wait_job, spent, ticks, debt) = fields
            e = dict(tick=int(tick),kind=kind,core=int(core),irq=int(irq),pc=int(pc,16),
                     job=int(job),done=int(done),target=int(target,16),serial=int(serial),
                     wait_job=int(wait_job),spent=int(spent),ticks=int(ticks),debt=int(debt))
            assert WINDOW[0] <= e['tick'] < WINDOW[1] and e['irq'] in (0,1)
            assert (e['core'],e['pc']) == KINDS[e['kind']]
            events.append(e)
        elif fields[0] == 'dnbox-late-wait-ble':
            k = ('job','done','entered','irq','serial','wait_job','n','base_eighth_cycles','first','last')
            e = dict(zip(k,map(int,fields[1:]),strict=True))
            assert WINDOW[0] <= e['first'] <= e['last'] < WINDOW[1]
            assert e['entered'] in (0,1) and e['irq'] in (0,1)
            assert 0 < e['n'] <= e['base_eighth_cycles']
            assert not e['entered'] or e['job'] != e['done']
            assert not e['wait_job'] or e['serial']
            buckets.append(e)
    assert footer == [*WINDOW,len(events),len(buckets),0] and events and buckets
    keys='job done entered irq serial wait_job'.split()
    assert len(set(tuple(b[k] for k in keys) for b in buckets))==len(buckets)
    return events,buckets

def analyze(events,buckets):
    active={}
    matched={}
    excluded=collections.Counter()
    lifecycle=collections.defaultdict(list)
    for i,e in enumerate(events):
        # Audio runs in C0's IRQ. Its wait edges are paired as same-core
        # entry/exit at the same IRQ level marker and mailbox generation.
        if e['core']==1 and e['irq']:
            excluded['c1_irq_marker']+=1
            continue
        key=(e['irq'],e['job'])
        if e['kind']=='wait-enter':
            assert key not in active
            assert not e['serial'] or e['wait_job']==e['job']
            active[key]=(i,e)
        elif e['kind'] in ('wait-ok','wait-fault'):
            if key not in active:
                excluded['clipped_or_unmatched_wait_return']+=1
                continue
            begin_i,begin=active.pop(key)
            assert begin['tick']<=e['tick'] and begin['irq']==e['irq']
            assert begin['serial']==e['serial'] and begin['wait_job']==e['wait_job']
            if e['kind']=='wait-fault' or e['done']!=e['job']:
                excluded['fault_or_changed_job']+=1
                continue
            matched[begin_i]=(begin,e,i)
        else:
            lifecycle[e['job']].append((i,e))
    excluded['clipped_right_wait']=len(active)
    complete={}
    for job,rows in lifecycle.items():
        begin=[i for i,e in rows if e['kind']=='publish' and e['done']!=job]
        enter=[i for i,e in rows if e['kind'] in ('jobs-enter','fx-enter') and e['done']!=job]
        ack=[i for i,e in rows if e['kind']=='ack' and e['done']==job]
        if len(begin)==len(enter)==len(ack)==1 and begin[0]<enter[0]<ack[0]:
            idx=[begin[0],enter[0],ack[0]]
            t=[events[i]['target'] for i in idx]
            assert t[0]==t[1]==t[2]==events[idx[1]]['pc']
            complete[job]=idx
        else:
            excluded['incomplete_or_ambiguous_lifecycle']+=1
    admitted={}
    instrumented_serials={}
    for bi,(b,e,ei) in matched.items():
        if b['job']==b['done']:
            excluded['immediate_wait']+=1
            continue
        j=b['job']
        if j not in complete or not complete[j][0] < bi < complete[j][2] < ei:
            excluded['missing_ordered_lifecycle']+=1
            continue
        assert b['target']==e['target']==events[complete[j][1]]['pc']
        if b['serial']:
            assert b['serial'] not in instrumented_serials
            instrumented_serials[b['serial']]=j
        assert j not in admitted
        admitted[j]={'c0_wait_ticks':e['tick']-b['tick'],'start':b['tick'],'end':e['tick'],
                     'c0_irq':b['irq'],'c1_target':events[complete[j][1]]['kind']}
    charges=collections.Counter()
    inside=collections.Counter()
    non_idle=collections.Counter()
    for row in buckets:
        phase='idle' if row['job']==row['done'] else 'active' if row['entered'] else 'pending'
        charges[phase,'irq' if row['irq'] else 'cooperative']+=row['base_eighth_cycles']
        if phase!='idle':
            non_idle[row['job']]+=row['base_eighth_cycles']
        s=row['serial']
        if s in instrumented_serials and row['job']==row['wait_job']==instrumented_serials[s] and phase!='idle':
            # Observation-order membership ONLY; not calibrated cross-core wall-time overlap.
            inside[s]+=row['base_eighth_cycles']
    return dict(complete_jobs=complete,admitted_c0_waits=admitted,
                excluded=dict(excluded),ble_charges_base_ticks={'.'.join(k):v for k,v in charges.items()},
                non_idle_ble_charge_by_job=dict(non_idle),
                ble_charges_same_inflight_job_in_observation_order=dict(inside) if instrumented_serials else None)

def verify(canonical, observed):
    a=json.loads((canonical/'score.json').read_bytes())
    assert (canonical/'score.json').read_bytes()==(observed/'score.json').read_bytes()
    dup={Path(file).name:sha for line in (observed/'exact-duplicates.sha').read_text().splitlines()
         for sha,file in [line.split(maxsplit=1)]}
    for file,k in (('flash.bin','nor_sha'),('ram.bin','ram_sha'),('dma.jsonl','dma_sha'),('dac.s16le','pcm')):
        assert dup[file]==a[k]
    log=(observed/'run'/'causal.log').read_bytes()
    assert dup['causal.log']==hashlib.sha256(log).hexdigest()
    e,b=parse(log.decode())
    return dict(window=WINDOW,canonical_hashes=dup,events=e,buckets=b,analysis=analyze(e,b))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('canonical',type=Path);p.add_argument('observed',type=Path)
    a=p.parse_args()
    print(json.dumps(verify(a.canonical,a.observed),indent=2,sort_keys=True))
