from bisect import bisect_right
from collections import defaultdict
from pathlib import Path
import re,json
p=Path(__file__).resolve().parent
ll,rl=0x02000180,0x01c08000
base,end=0x02006d80,0x02007d78
locations={}
for row in (p/'pro-debug-lines.txt').read_text().splitlines():
 m=re.match(r'\s*([^\s]+)\s+([0-9]+|-)\s+(0[xX][0-9a-fA-F]+)(?:\s|$)',row)
 if m:
  a=int(m[3],16)
  if base<=a<end:
   # DWARF transitions to line 0 explicitly mark instructions without a source line.
   locations[a]=(m[1],int(m[2]) if m[2]!='-' else 0)
starts=sorted(locations)
assert len(starts)>350
def bucket(f,n,addr):
 if n==0:return 'unassigned_or_compiler_epilogue'
 if f=='s1c.c':
  if 368<=n<=529:return 'main_oscillator_inline'
  if 1002<=n<=1065:return 'amplitude_and_filter_envelopes'
  if 1066<=n<=1080 or 740<=n<=979:return 'control_rate_update'
  if 1103<=n<=1126:return 'sub_oscillator'
  if 1127<=n<=1158:return 'FM_modulator_and_carrier'
  if 1163<=n<=1177:return 'noise_and_level'
  if 1179<=n<=1207 or 539<=n<=601:return 'amp_and_filter'
 if f=='s1u.h' and 41<=n<=49:
  if 0x2007ac8<=addr<0x2007b0a:return 'sub_oscillator'
  if 0x2007b54<=addr<0x2007bf8:return 'FM_modulator_and_carrier'
  return 'other_inline_sine'
 return 'other_source_and_inline_glue'
for lane in (867,900):
 cores=[defaultdict(int),defaultdict(int)]
 details=[defaultdict(int),defaultdict(int)]
 for row in (p/'op-runs'/f'observed-{lane}'/'run.log').read_text().splitlines():
  if not row.startswith('dnbox-heavy-op,'):continue
  _,c,pc,n,t=row.split(',')
  a=int(pc,16)-rl+ll
  if not base<=a<end:continue
  j=bisect_right(starts,a)-1
  f,line=locations[starts[j]] if j>=0 else ('none',0)
  cores[int(c)][bucket(f,line,a)]+=int(t)
  details[int(c)][f+':'+str(line)]+=int(t)
 for c in (0,1):
  sort=lambda x,k: [(n,round(t/2880,3)) for n,t in sorted(x.items(),key=lambda z:-z[1])[:k]]
  print(json.dumps(dict(lane=lane,core=c,total_generic_us=round(sum(cores[c].values())/2880,3),source_groups_us=sort(cores[c],30),hot_source_lines_us=sort(details[c],15))))
