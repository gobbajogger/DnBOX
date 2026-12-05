import hashlib,json,struct,sys
from pathlib import Path
p=Path(sys.argv[1])
rows=[(4400+3*i,s,n,88) for i,n in enumerate([48,52,55,59,62,65]) for s in (0x91,0x92)]
steps=((0,((0x99,(36,38,41)),(0x9a,(36,38,41)),(0x99,(46,)),(0x9a,(46,)))),
       (1,((0x99,(45,50,37)),(0x9a,(45,50,37)))),
       (2,((0x99,(39,49,51)),(0x9a,(39,56,49)))),
       (4,((0x99,(42,)),(0x9a,(42,)))),
       (8,((0x99,(46,)),(0x9a,(46,)))))
for t,vel in ((4720,64),(6600,127)):
    rows.extend((t+dt,st,k,vel) for dt,gs in steps for st,keys in gs for k in keys)
tape=";".join(f"{t}:{s:02X}{k:02X}{v:02X}" for t,s,k,v in rows)+"\n"
assert hashlib.sha256(tape.encode()).hexdigest()=='616b847c87cfaa251c818e9659d725db1353babb7b5454e50ce3e04de9e3fac2'
(p/'tape.txt').write_text(tape)
offset=list(struct.unpack('<39I',(p/'layout.bin').read_bytes()))
assert offset[:3]==[0x1dbc,0xe44,0x1674]
def col(name,addr,width): return dict(name=name, addr=addr, width=width)
addr=[col('stage',0x1c3b8f4,4),col('stage_arg',0x1c3b8f0,4),
      col('job_mask',0x1c3b5f4,1),col('run_job_delta',0x1c5278c,4),
      col('s1_hot_delta',0x1c52794,4)]
rd=['bd','sd','lt','mt','ht','rs','cp','ch','oh','cr','rd']
r8=['bd','sd','lt','mt','ht','rs','cl','cp','ma','cb','cy','ch','oh']
addr += [col('909_'+n,0x1c64848+o,4) for n,o in zip(rd,offset[3:14])]
addr += [col('808_'+n,0x1c66604+o,1) for n,o in zip(r8,offset[14:27])]
labels=['running','cur','st_slice','v0_on','v0_snap','v0_pos','v0_g','v1_on','v1_snap','v1_pos','v1_g']
addr += [col('brk_'+n,0x1c6bd00+o,1 if n in ('running','cur','st_slice','v0_on','v1_on') else 4) for n,o in zip(labels,offset[27:38])]
# Validate structure-derived fields and wide members, including ADPCM as first member.
assert offset[30:33]==[0xd58,0xd5c,0xd60] and offset[34:37]==[0x1198,0x119c,0x11a0]
for lane,base in enumerate((0x1c61e88,0x1c63368)):
    for i in range(6):
        addr.extend(col(f'v{lane}_{i}_{field}',base+i*184+off,1) for field,off in (('root',940),('stage',941)))
addr += [col(f'hit{kit}_{i}',0x1c3c3ac+4*(11*kit+i),4) for kit in range(2) for i in range(11)]
assert len({x['addr'] for x in addr})==len(addr)
(p/'schema.json').write_text(json.dumps(addr,indent=2)+'\n')
(p/'watch.txt').write_text(','.join(f"{a['addr']:x}:{a['width']}" for a in addr)+'\n')
