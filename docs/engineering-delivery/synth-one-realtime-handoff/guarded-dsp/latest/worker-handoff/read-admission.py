"""Read cumulative S1 worker counters from a matching native ELF and one or two RAM captures."""
import argparse,json,re,struct,subprocess
from pathlib import Path

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('elf',type=Path)
p.add_argument('end',type=Path)
p.add_argument('--subtract',type=Path)
a=p.parse_args()
syms=subprocess.check_output(['nm','-S',a.elf],text=True)
symbols={k:(int(v,16)-0x1c00000,int(n,16)) for v,n,k in re.findall(r'^([0-9a-f]+) ([0-9a-f]+) \w (s1c_worker_\w+)$',syms,re.M)}
names=('total','no_area','short','mono','noise','lifecycle','less_than_three_voices',
       'moving_control','moving_lfo','eligible','asked','launched_jobs','denied',
       'aborts','accepted')
def words(ram,k,want):
 offset,size=symbols[k]
 assert size==want*4 and 0<=offset<=len(ram)-size
 return struct.unpack_from('<'+str(want)+'I',ram,offset)
def read(path):
 ram=path.read_bytes()
 return words(ram,'s1c_worker_admit',len(names)),words(ram,'s1c_worker_first_control',150)

def validate(entry, control):
 result=dict(zip(names,entry))
 assert min(entry)>=0 and min(control)>=0
 assert sum(entry[1:10])==result['total']
 assert result['moving_control']+result['moving_lfo']==sum(control)
 return result
def outstanding(r):
 pending=r['asked']-r['denied']-r['accepted']
 assert pending>=0 and r['asked']<=r['eligible']
 return pending
entry,control=read(a.end)
pending_at_end=outstanding(validate(entry,control))
pending_at_start=0
if a.subtract:
 before,bcontrol=read(a.subtract)
 pending_at_start=outstanding(validate(before,bcontrol))
 entry=tuple(x-y for x,y in zip(entry,before))
 control=tuple(x-y for x,y in zip(control,bcontrol))
result=validate(entry,control)
assert result['accepted']==result['asked']-result['denied']+pending_at_start-pending_at_end
result['unconsumed_at_start']=pending_at_start
result['unconsumed_at_end']=pending_at_end
result['first_moving_control_frames']={i:v for i,v in enumerate(control) if v}
print(json.dumps(result,indent=2))
