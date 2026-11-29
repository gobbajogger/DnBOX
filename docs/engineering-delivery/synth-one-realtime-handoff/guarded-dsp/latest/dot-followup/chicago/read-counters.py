#!/usr/bin/env python3
import json,re,struct,subprocess,sys
from pathlib import Path
elf,ram=sys.argv[1:]
data=Path(ram).read_bytes()
syms=subprocess.check_output(['nm','-S',elf],text=True)
match=re.findall(r'^([0-9a-f]+) ([0-9a-f]+) \w (ck_(?:diag_sparse_frames|hold_\w+|motion_\w+|reject_masks|secondary_masks))$',syms,re.M)
assert any(n=='ck_diag_sparse_frames' for a,z,n in match)
res={}
for a,z,n in match:
 off=int(a,16)-0x1c00000
 size=int(z,16)
 assert off>=0 and off+size<=len(data) and size in (4,32,256)
 words=struct.unpack_from('<'+str(size//4)+'I',data,off)
 res[n]=words[0] if size==4 else {str(i):v for i,v in enumerate(words) if v}
print(json.dumps(res,indent=2,sort_keys=True))
