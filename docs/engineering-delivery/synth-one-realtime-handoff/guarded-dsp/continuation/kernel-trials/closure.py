"""Audit every direct control transfer decoded by the vendor inside the copied image."""
import re,subprocess,sys,os,json
from pathlib import Path
e=Path(sys.argv[1])
sy={}
for r in subprocess.check_output(['nm','-nS',e],text=True,stderr=subprocess.DEVNULL).splitlines():
 f=r.split()
 if len(f) in (3,4):sy[f[-1]]=int(f[0],16)
lo,hi,ram,end=[sy[x] for x in ('_s1_hot_load','_s1_hot_load_end','_s1_hot_start','_s1_hot_limit')]
assert hi-lo<=end-ram
assert end==sy['_crt_status'] and sy['_s1_hot_controller_end']<ram
obj=Path(os.environ['JIELI_TOOLCHAIN'])/'common/bin/objdump'
rows=subprocess.check_output([obj,'-d','--mcpu=r3',f'--start-address={lo:#x}',f'--stop-address={hi:#x}',e],text=True).splitlines()
bad=[]; good=0
for i,row in enumerate(rows):
 if not re.match(r'\s*\w+:\s+[0-9a-f]{2}',row):continue
 if '<unknown instruction>' in row: raise ValueError(row)
 if not re.search(r'\b(?:call|goto|tbb|tbh|tbw|tbd)\b',row):continue
 dest=re.search(r':\s*([0-9a-f]+)\s*>',row)
 if not dest and i+1<len(rows) and not re.match(r'\s*\w+:\s+[0-9a-f]{2}',rows[i+1]):
  dest=re.search(r':\s*([0-9a-f]+)\s*>',rows[i+1])
 if not dest or not lo<=int(dest[1],16)<hi:bad.append(row.strip())
 else:good+=1
print(json.dumps({'code_bytes':hi-lo,'reserved':end-ram,'inside_direct_transfers':good,'outside_or_unknown':bad},indent=2))
sys.exit(bool(bad))
