"""Read-only phase-zero fixed64 A/B receipt for #867+#900, no rerun."""
import hashlib,json,os,struct,subprocess,sys
from pathlib import Path
r=Path('/tmp/dnperf')
src=r/'src/docs/engineering-delivery'
sys.path.insert(0,str(src/'synth-one-realtime-handoff/fixture'))
from dma_score import score_dma_trace
sys.path.insert(0,str(r/'matrix-next-156'))
from strict_witness import strict_geometry
def h(data):return hashlib.sha256(data).hexdigest()
case='p867-900-directpair'
work=Path(__file__).resolve().parent/'p867-fixed64-ab'
baseelfs = {'donor':r/'chicagofixed64diag/build/nightly-direct-pro/smk37/x0x.elf', 'candidate': work/'candidate/build/nightly-direct-pro/smk37/x0x.elf'}
syms_by_label={}
rows={}
dac={}
seeds=[]
failures={}
layout=r/'layout/target-layout.bin'
ck=src/'s1-combined-20261202/dual-arrangement/check-load.py'
labels=('donor',) if '--donor-only' in sys.argv else ('donor','candidate')
for label in labels:
    e=baseelfs[label]
    root=work/f'{label}-pro-{case}'
    d=root/'plain02-ab-0-8500'
    seed=(root/'flash.bin').read_bytes()
    seeds.append(seed)
    assert len(seed)==1048576
    syms={}
    for l in subprocess.check_output([os.environ['DNBOX_NM'],'-nS',e],text=True).splitlines():
        f=l.split()
        if len(f) in (3,4):syms[f[-1]]=int(f[0],16)
    syms_by_label[label]=syms
    ram=(d/'ram.bin').read_bytes()
    dac[label]=(d/'dac.s16le').read_bytes()
    get=lambda k,o=0:struct.unpack_from('<I',ram,syms[k]-0x01c00000+o)[0]
    assert get('x0x_dbg') == 0x44424731 and len(dac[label])%2048==0
    log=(d/'run.log').read_text()
    assert all(f'usb out: {ch} {note} 58' in log for ch in ('91','92') for note in ('30','34','37','3b','3e','41'))
    load=json.loads(subprocess.check_output([sys.executable,'-B',str(ck),str(layout),str(e),str(d/'ram.bin'),
                    '--programs','867','900','--roots','48','52','55','59','62','65'],text=True))
    trace=d/'dma.jsonl'
    records=[json.loads(line) for line in trace.read_bytes().splitlines()]
    halves=strict_geometry(records,len(dac[label]),8500)
    dma=score_dma_trace(trace,syms['abuf'],halves,include_failed_edges=True)
    failures[label]=set(dma.pop('failed_edges'))
    assert load['load_verified']
    epoch=json.loads((d/'dma.jsonl').read_text().splitlines()[1])
    assert epoch['event']=='dma_epoch' and epoch['reason']=='arm'
    rows[label]=dict(elf_sha256=h(e.read_bytes()),package_sha256=h((root/'run.fwsc').read_bytes()),
        peak_us=get('x0x_dbg',8),guard=get('eng_guard_count'),xrun=get('audio_xruns'),dma=dma,load=load,
        nor_unchanged=seed==(d/'flash.bin').read_bytes(),nor_no_writes='flash: 0 erases / programs' in log,
        dac_halves=len(dac[label])//2048,dma_epoch_tick=epoch['tick'],
        sha256={k:h((d/k).read_bytes()) for k in ('dac.s16le','dma.jsonl','ram.bin','run.log','flash.bin')})
assert rows['donor']['elf_sha256']=='66ed4ea702912ee3a16dff32c12a97956d8b7949125ad32369870c96e943e339'
if len(labels)==1:
    print(json.dumps(rows['donor'],indent=2,sort_keys=True))
    raise SystemExit(0)
assert rows['candidate']['elf_sha256']=='a39393341506b602820778be3e05510de414c2626026f621d1cb5fa34249e412'
for lo,hi in ((0x9d000,0xb9000),(0xbb000,0x100000)):
    assert seeds[0][lo:hi]==seeds[1][lo:hi]
a,b=(dac[k] for k in ('donor','candidate'))
diff=[i//2048+1 for i in range(0,min(len(a),len(b)),2048) if a[i:i+2048]!=b[i:i+2048]]
clean_diff=[i for i in diff if i>2 and not any(i in f for f in failures.values())]
prefix_limit=min(min(f) if f else (len(a)//2048)+1 for f in failures.values())
result=dict(dac_common_both_dma_complete_different_halves=len(clean_diff),
 dac_first_common_both_dma_complete_difference=(clean_diff[0] if clean_diff else None),
 dac_before_either_first_dma_failure_identical=not any(i<prefix_limit for i in diff),
 case=case,phase_ms=0,duration_ms=8500,emulated_mhz=360,project_sha256=h(seeds[0][0x9d000:0xad000]),
 rows=rows,dac_identical=a==b,dac_common_span_different_halves=len(diff),dac_first_different_half=diff[0] if diff else None,
 dma_epoch_delta=rows['candidate']['dma_epoch_tick']-rows['donor']['dma_epoch_tick'])
log=(work/f'candidate-pro-{case}/plain02-ab-0-8500/run.log').read_text().splitlines()
window=[tuple(map(int,ln.split(',')[1:])) for ln in log if ln.startswith('dnbox-pc-count-window,')]
pcs={}
for line in log:
    if line.startswith('dnbox-pc-count,'):
        _,c,p,n=line.split(',')
        key=int(c),int(p,16)
        assert key not in pcs
        pcs[key]=int(n)
if window:
    assert window==[(12672000000,24192000000,len(pcs))]
    names=('osc_pair_plain02','voice_generic_env_decay_xip','voice_generic_env_fallback_xip')
    symbols=syms_by_label['candidate']
    hot_delta=symbols['_s1_hot_start']-symbols['_s1_hot_load']
    assert symbols['voice_run_generic']==0x2006fe2
    # Fast leaf executes once per voice. There are 1..6 active slots on
    # each admitted frame. Use measured exact terms and a bounded range,
    # not generic profile predicate passes (those do not imply leaf use).
    assert symbols['osc_pair_plain02']==0x2066f00
    leaf_count=[pcs.get((c,symbols['osc_pair_plain02']),0) for c in (0,1)]
    # Cross-check the actual unique branch call instruction in the copied
    # caller against the XIP prologue. This never counts an unadmitted term.
    callsite_count=[pcs.get((c,0x20075e6+hot_delta),0) for c in (0,1)]
    assert all(abs(a-b)<=1 for a,b in zip(leaf_count,callsite_count)), (leaf_count,callsite_count)
    n=sum(leaf_count)
    result['candidate_engagement'] = dict(window=window[0][:2],calls_by_core=leaf_count,callsite_calls_by_core=callsite_count,
        admitted_frame_bounds=[(n+5)//6,n],
        envelope_transition_calls={name:[pcs.get((c,symbols[name]),0) for c in (0,1)] for name in names[1:]})
else:
    result['candidate_engagement']=None
print(json.dumps(result,indent=2,sort_keys=True))
