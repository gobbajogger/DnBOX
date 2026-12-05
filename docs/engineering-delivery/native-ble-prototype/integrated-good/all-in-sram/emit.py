import json,sys,struct,zlib
from pathlib import Path
p=Path(__file__).parent
plan=json.loads((p/'branches.json').read_text())
b=json.loads((p/'census-blank.json').read_text())
assert plan['elf']==b['elf_sha256'] and not plan['boot_authorized']
rows=sorted((int(k),v) for k,v in plan['fixups'].items())
veneers=sorted((int(k),v) for k,v in plan['veneers'].items())
body=[x for site,v in rows for x in (site-b['load'],int.from_bytes(bytes.fromhex(v[2]),'little'),int.from_bytes(bytes.fromhex(v[3]),'little'))]
h=[0x58494644,len(rows),0]
table=h+[zlib.crc32(struct.pack('<'+'I'*(len(h)+len(body)),*(h+body)))]+body
assert 4*len(table)==plan['table_bytes']
assert [addr for addr,_ in veneers]==list(range(plan['xip_veneer'][0],plan['xip_veneer'][0]+4*len(veneers),4))
def emit(name,data):
    (p/name).write_text(''.join(f'LONG(0x{v:08x})\n' for v in data))
emit('fixups.ld',table)
emit('veneers.ld',[int.from_bytes(bytes.fromhex(v[1]),'little') for _,v in veneers])
