#!/usr/bin/env python3
"""Exclusive generic-voice and room leaf instruction makeup, exact patched PCs."""
import bisect,subprocess,re,json,sys
from collections import Counter
from pathlib import Path
from linegroups import tables
d=Path(__file__).parent.parent
elf=d/'all-sram/build/perm-final/smk37/x0x.elf'
dbg=d/'all-sram/build/perm-lines/smk37/x0x.elf'
strings=subprocess.check_output([str(d/'llvm/bin/llvm-nm'),'-S',str(elf)],text=True).splitlines()
names={'voice_run_generic','s1c_render','finish_room_span','phaser_ch','shape_morph'}
sym={}
for l in strings:
 t=l.split()
 if len(t)==4 and t[-1] in names:
  a,n=map(lambda x:int(x,16),t[:2]);sym[t[-1]]=(a,a+n)
assert names<=sym.keys()
lk=tables(elf,dbg,{'voice_run_generic':sym['voice_run_generic']})
dis={}
asm=(d/'all-sram/build/perm-final/smk37/x0x.dis').read_text()
for l in asm.splitlines():
 m=re.match(r"^\s*([0-9a-f]+):\s+(?:[0-9a-f]{2}\s+)+(.*)$",l)
 if m:dis[int(m[1],16)]=m[2].strip()
def cls(x):
 if x is None or 'unknown instruction' in x:return 'opaque'
 if '[sp' in x or '[--sp' in x or 'sp++' in x:return 'stack'
 if '[' in x:return 'memory'
 if x.startswith(('if','goto','call','rts')):return 'control-transfer'
 if '(f)' in x:return 'FP'
 return 'integer-and-other'
order=sys.argv[1]
costs=[Counter(),Counter()]; osc=[Counter(),Counter()]
top=[Counter(),Counter()]
for l in (d/'profile'/('charge-'+order)/'run.log').read_text().splitlines():
 if not l.startswith('dnbox-op-cost,'):continue
 _,c,a,n,t=l.split(','); c=int(c);a=int(a,16);n=int(n);t=int(t)
 if 0x01c09400<=a<0x01c128e0:a=(a-0xffc08d80)&0xffffffff
 names_at=[k for k,(b,e) in sym.items() if b<=a<e]
 if not names_at:continue
 assert len(names_at)==1
 k=names_at[0]; cl=cls(dis.get(a))
 costs[c][(k,cl)]+=t
 if k=='voice_run_generic' and (ln:=lk(a,k)) and 280<=ln<=506:
  osc[c][cl]+=t
  top[c][(a,ln,cl,dis.get(a,'?'))]+=t
out=dict(order=order,modeled_charge_us=[{f'{k}.{cl}':round(t/2880,3) for (k,cl),t in sorted(v.items())} for v in costs],
    oscillator_charge_us=[{k:round(t/2880,3) for k,t in v.most_common()} for v in osc],
    hottest_oscillator=[[[hex(a),ln,cl,op,round(t/2880,3)] for (a,ln,cl,op),t in v.most_common(24)] for v in top])
print(json.dumps(out,indent=2))
