"""Read native worker handoff refusals. One count per poll, not frames or cycles."""
import json,re,struct,subprocess,sys
from pathlib import Path
elf,ram=sys.argv[1:]
data=Path(ram).read_bytes()
s=subprocess.check_output(['nm','-S',elf],text=True)
rows={}
for addr,size,name in re.findall(r'^([0-9a-f]+) ([0-9a-f]+) \w (eng_s1_claim_\w+)$',s,re.M):
 start,n=int(addr,16)-0x1c00000,int(size,16)//4
 assert start>=0 and start+n*4<=len(data) and n in (1,8)
 m=struct.unpack_from('<'+'I'*n,data,start)
 rows[name]=m[0] if n==1 else {str(i):v for i,v in enumerate(m) if v}
assert len(rows)==4
print(json.dumps(rows,indent=2,sort_keys=True))
