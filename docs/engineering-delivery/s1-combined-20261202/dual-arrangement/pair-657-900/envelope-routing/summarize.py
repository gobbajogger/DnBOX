from collections import Counter,defaultdict
from pathlib import Path
import hashlib,json,sys

def hashof(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()

run=Path(sys.argv[1])
if len(sys.argv)>2:
    comparator=Path(sys.argv[2])
    files=('dac.s16le','dma.jsonl','ram.bin','flash.bin')
    for n in files:
        assert (run/n).stat().st_size > 0
        assert hashof(run/n)==hashof(comparator/n),n
    print('Same complete DAC, independent DMA trace, RAM and NOR')
counts = defaultdict(Counter)
cases=('active','fast','control','amp_decay','filt_decay','amp_any_follow','filt_any_follow','both_any_follow',
       'amp_decay_follow','filt_decay_follow','both_decay_follow','filt_control_follow','amp_fixed','filt_fixed','both_fixed')
timers=[]
with (run/'run.log').open() as f:
    for ln in f:
        if ln.startswith('dnbox-env-other,'):
            _,t,c,l,*_=ln.strip().split(',')
            counts[int(c),int(l)]['nongrouped_or_other']+=1
        if not ln.startswith('dnbox-env,'): continue
        _,t,c,l,*raw=ln.strip().split(',')
        assert len(raw)==len(cases),(ln,raw)
        now=int(t);timers.append(now)
        m=dict(zip(cases,(int(x,16) for x in raw)))
        assert m['fast'] & ~m['active']==0
        assert m['control'] & ~m['active']==0
        for k in ('amp_any_follow','filt_any_follow','both_any_follow','amp_decay_follow','filt_decay_follow','both_decay_follow','filt_control_follow'):
            assert m[k] & ~m['fast']==0
        assert m['both_decay_follow'] & ~(m['amp_decay_follow'] & m['filt_decay_follow'])==0
        assert m['filt_control_follow'] & ~(m['control'] & m['filt_any_follow'])==0
        assert (m['amp_fixed'] | m['filt_fixed']) & ~m['fast']==0
        assert m['both_fixed']==m['amp_fixed'] & m['filt_fixed']
        d=counts[int(c),int(l)]
        d['grouped_frames']+=1
        d.update({k:v.bit_count() for k,v in m.items()})
        d['frames_with_joint_decay_follow']+=bool(m['both_decay_follow'])
        d['frames_with_any_filt_follow']+=bool(m['filt_any_follow'])
assert timers, 'zero grouped entries: verify window, ABI, fixture and relocation'
print('observed ticks',min(timers),max(timers))
for (core,lane),cnt in sorted(counts.items()):
    print('core',core,'lane',lane,json.dumps(cnt,sort_keys=True))
