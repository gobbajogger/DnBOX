"""Test-only, Pro: make the two BREAK decoder placement arms from one linked executable."""
import re,subprocess,sys
from pathlib import Path
import hashlib,json,os
root=Path(__file__).resolve().parent
source=root/'source'
build=source/'build/d0-break-elite'
record=build/'smk37-elite'
elf_path=record/'x0x.elf'
app_path=record/'x0x.bin'
pack_name='x0x-smk37-elite.fwsc'
vals={k:(record/(k+'.img')).read_bytes() for k in ('fdata','xdata','fittab')}
sys.path.insert(0,str(source/'tools'))
import fm1pkg_make as pkg,add_ctl
pkg.set_board('smk37')
pkg.SDK=Path(sys.argv[1]).resolve()
original=(build/pack_name).read_bytes()
identity=add_ctl.logical_of(original)[0]
loader=(record/'loader/ota.bin').read_bytes()
def package(app):return pkg.ufw(pkg.flash_image(app,pkg.KEY),loader,identity,**vals)
def digest(data):return hashlib.sha256(data).hexdigest()
syms={t[-1]:int(t[0],16) for line in subprocess.check_output(['nm','-S',elf_path],text=True).splitlines() if len(t:=line.split()) in (3,4)}
rows=subprocess.check_output(['readelf','-SW',elf_path],text=True)
data=re.search(r'\]\s+\.data\s+PROGBITS\s+([0-9a-f]+)\s+([0-9a-f]+)\s+([0-9a-f]+)',rows)
base,file_base,length=(int(x,16) for x in data.groups())
off=syms['eng_live_break_routing']-base
assert 0<=off<length
image_off=syms['_data_load']-0x02000120+off
elf_off=file_base+off
app=app_path.read_bytes()
elf=elf_path.read_bytes()
assert app[image_off]==elf[elf_off]==1
assert package(app)==original,'frozen original package reproduction failed'
raw={}
for label,value in [(str(n),n+1) for n in range(2)]:
 dest=root/('elite-break-'+label)
 dest.mkdir()
 for k,v in vals.items():(dest/(k+'.img')).write_bytes(v)
 pb=app[:image_off]+bytes([value])+app[image_off+1:]
 el=elf[:elf_off]+bytes([value])+elf[elf_off+1:]
 assert sum(a!=b for a,b in zip(pb,app))==(value!=1)
 assert sum(a!=b for a,b in zip(el,elf))==(value!=1)
 (dest/'x0x.elf').write_bytes(el)
 (dest/pack_name).write_bytes(package(pb))
 raw[label]={'native_elf_sha256':digest(el),'native_app_sha256':digest(pb)}
 subprocess.run([sys.executable,Path(os.environ.get('DNBOX_HANDOFF','/tmp/s1-continue/handoff'))/'fixture/stage.py',source,'elite',dest/'stage','--model-build',dest],check=True)
(root/'elite-break-identity.json').write_text(json.dumps({'image_offset':image_off,'elf_offset':elf_off,'arms':raw},indent=2)+'\n')
