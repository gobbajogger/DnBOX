"""Check both models' linked data, boot handoff and complete controller receipts."""
import hashlib
import json
import re
import struct
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
model = sys.argv[1]
evidence = root.parent / 'dnbox-codegen-evidence'
candidate = evidence / f'stock-delay-upper-data-{model}'
baseline = evidence / f'pool-exact909-{model}'
elf = candidate / 'x0x.elf'

def symbols(elf):
    output = subprocess.check_output(['nm', '-S', elf], text=True, stderr=subprocess.DEVNULL)
    return {f[-1]: (int(f[0],16), int(f[1],16) if len(f)==4 else 0)
            for line in output.splitlines() if len(f:=line.split()) in (3,4)}

def sections(elf):
    output = subprocess.check_output(['readelf','-SW',elf],text=True)
    expression = re.compile(r'\[\s*\d+\]\s+(\.\S+)\s+(\S+)\s+([0-9a-f]+)\s+[0-9a-f]+\s+([0-9a-f]+)\s+\S+\s+(\S+)')
    return {n:(kind,int(addr,16),int(size,16),flags)
            for n,kind,addr,size,flags in expression.findall(output)}

sym, frozen = symbols(elf), symbols(baseline / 'x0x.elf')
sec, refsec = sections(elf), sections(baseline / 'x0x.elf')
names = ('original_workspace','brk_side','mst')
data = sorted((sym[n][0],sum(sym[n]),n) for n in names)
assert [b-a for a,b,n in data] == [sym[n][1] for a,b,n in data]
assert all(sym[n][1]==frozen[n][1] for n in names)
assert sorted(sym[n][1] for n in names)==[664,4392,5120]
assert data[0][0]==0x01c7d420 and data[-1][1]==0x01c7fbe0
assert all(x[1]==y[0] for x,y in zip(data,data[1:]))
assert sec['.top_data']==('NOBITS',data[0][0],10176,'WA'),sec['.top_data']
assert sym['_top_data_start'][0]==data[0][0] and sym['_top_data_end'][0]==data[-1][1]
for k in ('.ble_ram','.noinit','.c1stack','.xpool'):
    assert sec[k]==refsec[k],(k,sec[k],refsec[k])
assert sec['.ble_ram'][1]+sec['.ble_ram'][2]<=0x1c7d400
for n in ('ble_r','_guard0','_ustack_lo','_ustack_top','_guard1','_sstack_lo','_sstack_top','_s1_hot_controller_end'):
    assert sym[n]==frozen[n],n
assert sym['dly_buf'][1]==frozen['dly_buf'][1]==158400
assert not [(n,s) for n,s in sec.items() if 'X' in s[-1] and s[1]<0x1c80000 and sum(s[1:3])>0x1c7d400]
assert sym['_s1_hot_start'][0]==0x1c08000 and sym['_s1_hot_limit'][0]==0x1c0f400
assert sym['_s1_hot_limit'][0]<=sym['_data_start'][0] and sym['_bss_end'][0]<=sym['_pool_start'][0]
assert 0x1c74000-sym['_pool_end'][0]>=8192+512

image=(root.parent/'dnbox-native-sdk'/f'reference-{model}.ctl.img').read_bytes()
i=struct.unpack_from('<IHH15I',image)
assert i[0:3]==(0x43423058,2,68) and i[6]==2 and 0x01c01800==i[11]<i[12]==0x01c07ee0
digest=hashlib.sha256(image[:i[4]]).hexdigest()
assert digest==json.loads((baseline/f'{model}-arp-stage/inputs.json').read_text())['controller_sha256']
assert all(i[11]<=x<=i[12] for x in i[9:11])
assert all(0x02087000<=x<0x02097000 for x in i[7:9])
print('data only',sec['.top_data'],'objects',data,'guards',32,32)
print('ABI and IRQ/stack ranges unchanged',sec['.ble_ram'],sec['.noinit'], 'controller',digest)
print('controller entries, IRQ stack, RAM', [hex(x) for x in i[7:13]])
print('preserved wet delay',sym['dly_buf'][1], 'hot start/limit/copy bytes',hex(sym['_s1_hot_start'][0]),hex(sym['_s1_hot_limit'][0]),sym['_s1_hot_load_end'][0]-sym['_s1_hot_load'][0])
print('pool reserve/headroom',8192,0x1c72000-sym['_pool_end'][0])
