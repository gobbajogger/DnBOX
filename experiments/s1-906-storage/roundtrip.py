# SPDX-License-Identifier: GPL-3.0-only
# Host storage experiment only. Does not generate firmware.
import json,struct,lzma,sys
from pathlib import Path
p=Path(sys.argv[1])
source=json.loads((p/'ORIGINAL-PRESET-COMMANDS.json').read_bytes())['cases']
rows=[[struct.unpack('<I',struct.pack('<f',v))[0] for _,v in r['commands']] for r in source]
names=[r['name'].encode() for r in source]
ids=[i for i,_ in source[0]['commands']]
assert all([i for i,_ in r['commands']]==ids for r in source)

def vu(x):
 b=bytearray()
 while x>=128:b.append((x&127)|128);x>>=7
 b.append(x);return b
def read_vu(data,k):
 n=0;t=0
 while data[k]&128:n|=(data[k]&127)<<t;t+=7;k+=1
 return n|(data[k]<<t),k+1
d=[sorted(set(c)) for c in zip(*rows)]
ranks=[{k:i for i,k in enumerate(t)} for t in d]
nm=b''.join(x+b'\0' for x in names)
table=b''.join(vu(len(t))+b''.join(vu(v-(t[i-1] if i else 0)) for i,v in enumerate(t)) for t in d)
data=b''.join(struct.pack('<H',ranks[i][v]) for row in rows for i,v in enumerate(row))
blob=lzma.compress(nm+table+data,preset=9|lzma.PRESET_EXTREME)
got=lzma.decompress(blob)
at=0
dec_names=[]
for _ in names:
 end=got.index(b'\0',at)
 dec_names.append(got[at:end]);at=end+1
assert dec_names==names
dd=[]
for _ in ids:
 n,at=read_vu(got,at);t=[];prev=0
 for _ in range(n):
  v,at=read_vu(got,at);prev+=v;t.append(prev)
 dd.append(t)
dec=[t[i] for (_,i),t in zip(enumerate(v[0] for v in struct.iter_unpack('<H',got[at:])),dd*len(rows),strict=True)]
assert dec==[v for row in rows for v in row]
result=json.loads(Path(sys.argv[2]).read_text())
sm=[(int(v)+4095)//4096 for v in result['encoded_break_slot_B'].values()]
areas=(80*1024//4096,120*1024//4096)
free=[a-b for a,b in zip(areas,sm)]
old_bank=(len((p/'pack.private').read_bytes())+4095)//4096
new_bank=(len(blob)+4095)//4096
print(f'PASS {len(rows)} names and {len(dec)} exact parameter words')
print(f'Old tested {old_bank*4} KiB; experimental {len(blob)} B = {new_bank*4} KiB sector-rounded, not a native decoder')
print(f'Five BREAK offline storage uses {sum(sm)*4} KiB sectors; spare tail extents: {[x*4 for x in free]} KiB')
print(f'84 KiB current pack + 8 KiB directories => {4*(sum(free)-old_bank-2)} KiB for staging over both tails; not enough for whole-pack atomic replacement')
