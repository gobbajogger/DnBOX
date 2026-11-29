#!/usr/bin/env python3
"""Read Codex FM1 timing-map store trace: independent peer acceptance bounds.

Map adds mailbox fn, job, done and s1c_split len/READY/RELEASE watches.
Resolve every field from matching native ELF/layout, never from another build.
No per-frame firmware counter, no inference that published samples were consumed.
"""
import argparse, json
from pathlib import Path

REQUIRED = {'audio','mb_fn','mb_job','mb_done','work_len','work_ready','work_released'}

def map_labels(path):
    result={}
    for ln in path.read_text().splitlines():
        p=ln.split()
        if len(p)==3 and p[0]=='store':
            a=int(p[1],16)
            if a in result: raise ValueError(f'duplicate watched address {a:#x}')
            result[a]=p[2]
    missing=REQUIRED-set(result.values())
    if missing: raise ValueError(f'missing map fields: {sorted(missing)}')
    return result

def check(events, fn_values, tile, span):
    current_fn=None
    future_length=None
    future_ready_reset=False
    future_released_reset=False
    audio=None
    current=None
    chunks=[]
    callback_rows=[]
    def finish():
        nonlocal current
        if current is None: return
        current['fully_produced'] = current['published_frames']==current['length']
        current['minimum_accepted_timeline_frames']=current.pop('released_frames')
        current['maximum_accepted_timeline_frames']=current['published_frames']
        chunks.append(current)
        if audio is not None:
            audio['worker_launches']+=1
            audio['minimum_accepted_timeline_frames']+=current['minimum_accepted_timeline_frames']
            audio['maximum_accepted_timeline_frames']+=current['maximum_accepted_timeline_frames']
        current=None
    for tick,core,tag,v in events:
        if tag=='audio' and core==0:
            if v==1:
                if audio is not None: raise ValueError('nested trace audio start')
                audio=dict(tick=tick, worker_launches=0, minimum_accepted_timeline_frames=0,
                           maximum_accepted_timeline_frames=0, chicago_publishes=0, chicago_rollbacks=0)
            elif v==0 and audio is not None:
                finish()
                audio['end_tick']=tick
                callback_rows.append(audio)
                audio=None
            continue
        if tag=='mb_fn' and core==0:
            current_fn=v
            continue
        if audio is None:
            # Partial head/tail callbacks cannot be scored.
            continue
        if tag=='work_len' and core==0 and 0<v<=span:
            future_length=v
            future_ready_reset=future_released_reset=False
            continue
        if tag=='work_ready' and core==0 and v==0:
            future_ready_reset=True
            continue
        if tag=='work_released' and core==0 and v==0:
            future_released_reset=True
            continue
        if tag=='mb_job' and core==0:
            finish()
            if current_fn in fn_values:
                if not future_length or not future_ready_reset or not future_released_reset:
                    raise ValueError(f'job {v} at {tick}: no verified matching len/READY/RELEASE setup')
                current=dict(launch_tick=tick,job=v,length=future_length,published_frames=0,
                             released_frames=0,done_tick=None,cancelled=False)
                future_length=None
                future_ready_reset=future_released_reset=False
            continue
        if tag=='chicago' and core==1:
            audio['chicago_publishes']+=1
        if tag=='rollback' and core==0:
            audio['chicago_rollbacks']+=1
        if current is None: continue
        if tag=='mb_done' and core==1 and v==current['job']:
            if current['done_tick'] is not None: raise ValueError('same job acknowledged twice')
            current['done_tick']=tick
        elif tag=='work_ready' and core==1:
            expected=min(current['length'], current['published_frames']+tile)
            if v!=expected or v<=current['published_frames'] or current['done_tick'] is not None:
                raise ValueError(f'job {current["job"]} invalid publication {v} at {tick}')
            current['published_frames']=v
        elif tag=='work_released' and core==0 and v!=0:
            if v==0xffffffff:
                current['cancelled']=True
                continue
            expected=current['released_frames']+tile
            # RELEASE is after acquiring next tile, before adding that
            # tile's first sample. This proves every strictly earlier frame.
            if current['cancelled'] or v!=expected or v>=current['published_frames']:
                raise ValueError(f'job {current["job"]} invalid release {v} at {tick}')
            current['released_frames']=v
    if audio is not None:
        chunks=[c for c in chunks if c['launch_tick']<audio['tick']]
    names=('minimum_accepted_timeline_frames','maximum_accepted_timeline_frames')
    totals={k:sum(c[k] for c in callback_rows) for k in names}
    return dict(complete_callbacks=len(callback_rows), launch_count=len(chunks),
                fully_produced_jobs=sum(c['fully_produced'] for c in chunks),
                acknowledged_jobs=sum(c['done_tick'] is not None for c in chunks),
                jobs_proven_zero_consumed=sum(c[names[1]]==0 for c in chunks),
                totals=totals, callbacks=callback_rows, jobs=chunks,
                caveat='Final tile consumption is not witnessed by READY, ACK or a release. These are timeline-frame bounds, not active-voice counts or DMA qualification.')

def stores(log, labels):
    for ln in log.open():
        if not ln.startswith('store '): continue
        p=ln.split()
        if len(p)<5: raise ValueError(f'incomplete store trace: {ln}')
        _,t,c,a,v,*_=p
        a=int(a,16)
        if a not in labels or labels[a]=='pcm': continue
        if c not in ('0','1'): raise ValueError(f'unknown core serialization {c}')
        yield int(t),int(c),labels[a],int(v,0)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('map',type=Path)
    p.add_argument('log',type=Path)
    p.add_argument('--split-fn',action='append',type=lambda x:int(x,0),required=True,
                   help='address of split_upper dispatch target; repeat if relocated')
    p.add_argument('--tile',required=True,type=int,choices=(8,16))
    p.add_argument('--span',type=int,default=256)
    a=p.parse_args()
    print(json.dumps(check(stores(a.log,map_labels(a.map)),set(a.split_fn),a.tile,a.span),indent=2))

if __name__=='__main__': main()
