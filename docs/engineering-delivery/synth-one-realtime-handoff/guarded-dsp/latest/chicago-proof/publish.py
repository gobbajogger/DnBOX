"""Make matched simulator inputs with identical code and one different test data byte."""
from pathlib import Path
from subprocess import run,check_output,DEVNULL
import json,sys,shutil,os
root=Path(__file__).resolve().parent
scratch=root.parent.parent
src=root/'tree'
profile='stock909-live-chicago-once-proof-elite'
record=scratch/'dnbox-codegen-evidence'/profile
packname='x0x-smk37-elite.fwsc'
ref=record/'x0x.elf'
syms={t[-1]:int(t[0],16) for ln in check_output(['nm','-S',ref],text=True,stderr=DEVNULL).splitlines() if len(t:=ln.split()) in (3,4)}
sections=check_output(['readelf','-SW',ref],text=True).splitlines()
import re
data=next(re.search(r'\] \.data\s+PROGBITS\s+([0-9a-f]+)\s+([0-9a-f]+)\s+([0-9a-f]+)',row) for row in sections if '] .data ' in row)
base,elf_offset,len_data=(int(x,16) for x in data.groups())
offset=syms['eng_peer_chicago_test']-base
assert 0<=offset<len_data
flash_offset=syms['_data_load']-0x02000120+offset
elf=ref.read_bytes()
image=(record/'x0x.bin').read_bytes()
assert elf[elf_offset+offset]==image[flash_offset]==1
sys.path.insert(0,str(src/'tools'))
import fm1pkg_make as pkg,add_ctl
pkg.set_board('smk37')
pkg.SDK=scratch/'dnbox-native-sdk/checkout'
original=(record/packname).read_bytes()
identity=add_ctl.logical_of(original)[0]
loader=(src/'build'/profile/'smk37-elite/loader/ota.bin').read_bytes()
vals={k:(record/(k+'.img')).read_bytes() for k in ['fdata','xdata','fittab']}
def package(app):return pkg.ufw(pkg.flash_image(app,pkg.KEY),loader,identity,**vals)
assert package(image)==original
for arm,value in [('candidate',1),('control',2),('rollback',3)]:
 path=root/'proof'/arm; path.mkdir(exist_ok=True,parents=True)
 path_image=image[:flash_offset]+bytes([value])+image[flash_offset+1:]
 path_elf=elf[:elf_offset+offset]+bytes([value])+elf[elf_offset+offset+1:]
 (path/'x0x.bin').write_bytes(path_image);(path/'x0x.elf').write_bytes(path_elf)
 (path/packname).write_bytes(package(path_image))
 for key,blob in vals.items():(path/(key+'.img')).write_bytes(blob)
 fi=scratch/'dnbox-native-sdk/wet-518-retime-qualification'
 run([sys.executable,fi/'stage.py',src,'elite',path/'stage','--model-build',path],check=True)
 lines=['ms 5200 8000']
 for sym,add,tag in [('x0x_dbg',4,'half'),('x0x_dbg',16,'audio'),('x0x_dbg',32,'last_us'),('eng_peer_chicago_frames',0,'chicago'),('eng_peer_chicago_rollbacks',0,'rollback'),('eng_job_arg',0,'stretch'),('d8_frame',0,'frame')]:
  lines.append(f'store {syms[sym]+add:08x} {tag}')
 import struct
 offs=struct.unpack('<5I',(scratch/'dnbox-peer-chicago-rollback-evidence/split-layout.bin').read_bytes())
 lines.append(f'store {syms["original_workspace_b"]+offs[0]+offs[2]:08x} work_ready')
 for k in range(0,8192,4):lines.append(f'store {syms["abuf"]+k:08x} pcm')
 (path/'timing.map').write_text('\n'.join(lines)+'\n')
print(f'{len(image)} executable bytes shared apart from test data at {flash_offset:#x}; {len_data} bytes in .data')
