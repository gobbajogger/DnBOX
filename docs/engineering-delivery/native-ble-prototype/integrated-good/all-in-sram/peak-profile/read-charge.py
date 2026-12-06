from pathlib import Path
from collections import Counter
import bisect,hashlib,json,re,subprocess,sys
from linegroups import tables
root=Path(__file__).parent
d=root.parent
order=sys.argv[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def nm(p):
    rows=subprocess.check_output([str(d/'llvm/bin/llvm-nm'),'-S',str(p)],text=True).splitlines()
    result={}
    for l in rows:
        t=l.split()
        if len(t)==4 and t[-2].lower() in ('t','a','b'):
            lo,sz,kind,name=t
            result[name]=(int(lo,16),int(sz,16),kind.lower())
    return result
report=json.loads((root/('bracket-'+order+'.json')).read_text())
peak=report['peak']; run=root/('charge-'+order); elf=d/'all-sram/build/perm-final/smk37/x0x.elf'
assert sha(elf)=='b435f812a48c84b8f9c3bb53a80fb35f2ef42dc8f4ae7011b8c105178b0ff840'
assert all(sha(run/k)==v for k,v in report['all_hashes'].items()),'charge observation changed witness, flash, PCM or RAM'
assert [l for l in (run/'run.log').read_text().splitlines() if 'usb out:' in l]==[l for l in (root/('stage-'+order)/'run.log').read_text().splitlines() if 'usb out:' in l]
sym=nm(elf)
hot=peak['hot']
rb,sp,lo=(sym[x][0] for x in ('_s1_hot_start','_s1_hot_limit','_s1_hot_load'))
assert (rb-lo)&0xffffffff==hot
def orig(pc):return (pc-hot)&0xffffffff if rb<=pc<sp else pc
fun={}
for name,(pc,n,t) in sym.items():
    if t=='t' and n and name not in ("_start",):
        if pc not in fun or name in ('voice_run_generic','s1c_render','voice_run_prepared_edge','voice_run_prepared_steady_edge','voice_run_prepared','core2_fx','render_sub_jobs'):
            fun[pc]=(name,n)
starts=sorted(fun)
def at(pc):
    p=orig(pc)
    i=bisect.bisect_right(starts,p)-1
    if i>=0:
        q=starts[i]
        name,n=fun[q]
        if q<=p<q+n:return name, int(p==q)
    return 'unmapped',0
targets=('voice_run_generic','voice_run_prepared_steady_edge','voice_run_prepared_edge','voice_run_prepared')
lookup={}; status={}
dbg=d/'all-sram/build/perm-lines/smk37/x0x.elf'
if dbg.exists():
    ds=nm(dbg)
    for k in targets:
        try:
            a,n,_=sym[k]
            assert ds[k][:2]==(a,n),'debug symbol moved'
            lk=tables(elf,dbg,{k:(a,a+n)})
            assert lk,'no mappings'
            lookup[k]=lk;status[k]='exact body bytes and symbol bounds matched'
        except (ValueError,AssertionError,KeyError) as ex:status[k]=str(ex)
def source_group(line):
    if line is None:return 'unattributed'
    for k,a,b in (
        ('oscillator_inline',280,506),('env_held_fold_inline',927,948),('env_remaining',949,986),
        ('control_check',987,1001),('osc_dispatch',1002,1025),('sub_inline',1026,1052),
        ('fm_inline',1053,1085),('noise_inline',1086,1104),('filter_and_output',1105,1134),
        ('periodic_control_inline',710,790),('prepared_steady_body',1162,1220)):
        if a<=line<=b:return k
    return 'other_source'
costs=[Counter(),Counter()]; src=[Counter(),Counter()]; ent=[Counter(),Counter()]
hdr=None; seen=set()
for l in (run/'run.log').read_text().splitlines():
    if l.startswith('dnbox-op-window,'):
        assert hdr is None
        hdr=tuple(map(int,l.split(',')[1:])); continue
    if not l.startswith('dnbox-op-cost,'):continue
    _,c,pc,n,t=l.split(',')
    c,pc,n,t=int(c),int(pc,16),int(n),int(t)
    assert c in (0,1) and n>0 and t>=n and (c,pc) not in seen
    seen.add((c,pc))
    func,entry=at(pc);costs[c][func]+=t
    if entry:ent[c][func]+=n
    if func in lookup:src[c][func+'.'+source_group(lookup[func](orig(pc),func))]+=t
assert hdr==(peak['lo'],peak['hi'],len(seen)) and len(seen)>3000
assert all(c['voice_run_generic'] for c in costs),'peak did not run generic on both cores'
submits={}; spans=[]; masters=[]
for mark in peak['stages']:
    tick=mark['tick'];j=mark['job']
    if mark['kind']=='submit':submits[j]=mark
    elif mark['kind']=='done' and mark['done'] in submits:
        made=submits.pop(mark['done'])
        assert made['tick']<=tick
        name,entry=at(int(made['fn'],16))
        spans.append(dict(job=mark['done'],function=name,function_entry=bool(entry),arg=made['arg'],mask=made['mask'],
            submit_us=round((made['tick']-peak['lo'])/2880,3),done_us=round((tick-peak['lo'])/2880,3),
            remaining_to_callback_end_us=round((peak['hi']-tick)/2880,3)))
    elif mark['kind']=='master' and mark['mastered']:
        masters.append(dict(mix_frames=mark['mastered'],elapsed_us=round((tick-peak['lo'])/2880,3)))
report.update(elf_sha256=sha(elf),cpu_base_charge_us=[round(sum(c.values())/2880,3) for c in costs],
    cpu_symbol_charge_us=[{k:round(v/2880,3) for k,v in c.most_common(45)} for c in costs],
    voice_charge_us=[{k:round(v/2880,3) for k,v in c.most_common()} for c in src],
    voice_entry_count=[{k:c[k] for k in targets} for c in ent],debug_line_mapping=status,peer_spans=spans,post_master_markers=masters,charge_rows=len(seen))
print(json.dumps(report,indent=2))
