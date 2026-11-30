"""Watch every byte around the static data placement in a full real-input native run."""
from pathlib import Path
import os,sys,subprocess,shutil,hashlib,struct
r=Path(__file__).resolve().parent
profile,model=sys.argv[1:3]
code=r.parent/'dnbox-codegen-evidence'/f'{profile}-{model}'
scene=code/f'{model}-live-run/shift0';stage=code/f'{model}-arp-stage'
out=r/f'watch-{profile}-{model}';(out/'work').mkdir(exist_ok=True,parents=True)
names={f[-1]:int(f[0],16) for line in subprocess.check_output(['nm','-S',code/'x0x.elf'],text=True,stderr=subprocess.DEVNULL).splitlines() if len((f:=line.split())) in (3,4)}
# Candidate stores throughout the payload are expected. The negative control on
# the lower-only baseline also watches all bytes within the proposed payload.
addrs=set(range(0x1c7d3fc,0x1c7d420))|set(range(0x1c7fbe0,0x1c7fd80))
if profile=='pool-exact909':
 addrs.update(range(0x1c7d420,0x1c7fbe0))
# Include witnesses for normal BLE mailbox and hardware vectors.
addrs.update(range(names['ble_r'],names['ble_r']+60))
if profile!='pool-exact909':
 for obj in ('brk_side','original_workspace','mst'):
  addrs.add(names[obj])
 addrs.update(range(0x1c7fd80,0x1c80000))
addrs.update([0x1c7fff8,0x1c7fe00,0x1c7fe04,names['ble_boot_on']])
(out/'map').write_text('ms 0 8001\n'+''.join(f'store {a:08x} guard\n' for a in sorted(addrs)))
shutil.copyfile(stage/'seed.bin',out/'flash.bin')
env={k:v for k,v in os.environ.items() if not k.startswith(('FM1_','DNBOX_TIMING'))}
env.update(FM1_STRICT='1',FM1_NO_SKIP='1',FM1_BENCH_KEYS='@'+str(scene/'scene.keys'),FM1_USB_SEND=(scene/'scene.usb').read_text().strip(),FM1_DUMPRAM=str(out/'ram.bin'),FM1_DNBOX_PCM=str(out/'stereo.s16le'),FM1_DNBOX_DMA_TRACE=str(out/'dma.jsonl'),FM1_DNBOX_ABUF=f'{names["abuf"]:x}',DNBOX_TIMING_MAP=str(out/'map'))
with (out/'run.log').open('w') as log:
 subprocess.run([r.parent/'dnbox-per-core-service/target/release/fm1-live','--fwsc',stage/'bench.fwsc','--mhz','360','--shot','8000','--flash',out/'flash.bin','--usb'],check=True,env=env,cwd=out,stdout=log,stderr=subprocess.STDOUT)
for n in ['dma.jsonl','stereo.s16le','flash.bin','ram.bin']:
 assert (out/n).read_bytes()==(scene/n).read_bytes(),n
rows=[l.split() for l in (out/'run.log').read_text().splitlines() if l.startswith('store ')]
for lo,hi,label in [(0x1c7d400,0x1c7d420,'lower guard'),(0x1c7d420,0x1c7fbe0,'payload'),(0x1c7fbe0,0x1c7fc00,'upper guard'),(0x1c7fc00,0x1c7fc38,'SPL block'),(0x1c7fc38,0x1c7fd4c,'SPL pad'),(0x1c7fd4c,0x1c7fd80,'SDK boot info'),(names['ble_r'],names['ble_r']+32,'BLE mailbox'),(0x1c7fe00,0x1c80000,'vector witnesses')]:
 a=[q for q in rows if lo <= int(q[3],16) < hi]
 print(profile,model,label,'count',len(a),'first',a[:2],'last',a[-2:])
 if label in ('lower guard','upper guard','SPL pad') or (profile=='pool-exact909' and label=='payload'):
  assert not a
assert rows
ram=(out/'ram.bin').read_bytes()
def r(addr,size):
 return ram[addr-0x1c00000:addr-0x1c00000+size]
mb=struct.unpack('<16I',r(names['ble_r'],64))
assert mb[0:2]==(0x584d4258,2) and mb[8:11]==(2,0,0) and mb[15]>0,mb
assert any(mb[11:15]) and r(names['ble_up'],1)==b'\x01' and r(names['ble_boot_on'],1)==b'\x01'
print('BLE mailbox magic, ABI, READY, error, drops, irq bitmaps, polls',mb[0],mb[1],mb[8:])
print('BOOT_DEVICE_INFO',r(0x1c7fc00,56).hex())
if profile!='pool-exact909':
 for obj in ('brk_side','original_workspace','mst'):
  hits=sum(int(q[3],16)==names[obj] for q in rows)
  assert hits
  print(obj,hex(names[obj]),hits)
