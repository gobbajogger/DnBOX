from pathlib import Path
import os,re,struct,subprocess,sys
r=Path(os.environ['R']); o=r/'p627-chicago-window-owner'; native=r/'p627-chicago-window/build/nightly-direct-pro/smk37'
sys.path.insert(0,str(r/'src/tools'))
import fm1pkg_make as pkg,add_ctl
seed=(o/'1/raw.fwsc').read_bytes()
product,p=add_ctl.logical_of(seed)
hd=add_ctl._dec(p[:64]); records={}
for i in range(struct.unpack_from('<H',hd,8)[0]):
 e=add_ctl._dec(p[64+i*80:144+i*80])
 typ=struct.unpack_from('<H',e,0)[0]; off,count=struct.unpack_from('<II',e,8)
 blob=bytes(p[off:off+count]); assert pkg.crc16(blob)==struct.unpack_from('<H',e,4)[0]
 records[typ]=blob
assert set(records)=={0,100,101,103}
app=(o/'1/x0x.bin').read_bytes()
e=o/'1/x0x.elf'
syms={t[-1]:int(t[0],16) for l in subprocess.check_output([os.environ['DNBOX_NM'],'-nS',e],text=True).splitlines() if len(t:=l.split()) in (3,4)}
sec=next(re.search(r'\] \.data\s+PROGBITS\s+([0-9a-f]+)\s+([0-9a-f]+)\s+([0-9a-f]+)',s) for s in subprocess.check_output(['readelf','-SW',e],text=True).splitlines() if '] .data ' in s)
base, elf_off, size=map(lambda x:int(x,16),sec.groups())
rel=syms['eng_peer_chicago_test']-base; assert 0<=rel<size
app_off=syms['_data_load']-0x02000120+rel
assert app[app_off]==e.read_bytes()[elf_off+rel]==1
other=(o/'2/x0x.bin').read_bytes()
delta=[i for i,(x,y) in enumerate(zip(app,other)) if x!=y]; assert len(app)==len(other) and len(delta)==5 and app_off in delta
ids=[int(re.search(r'link id (0x[0-9a-f]+)',(o/f'build-{i}.log').read_text()).group(1),16).to_bytes(4,'little') for i in (1,2)]
chg=min(set(delta)-{app_off}); assert app[chg:chg+4]==ids[0] and other[chg:chg+4]==ids[1]
pkg.set_board('smk37')
def pack(img):
 flash=pkg.flash_image(img,pkg.KEY,(native/'fittab.img').read_bytes(),app_tail=(native/'app-tail.bin').read_bytes())
 return pkg.ufw(flash,records[100],product,xdata=records[101],fdata=records[103])
assert pack(app)==seed, 'reconstruction of control differs'
forced=app[:app_off]+b'\x02'+app[app_off+1:]
elf=e.read_bytes()
(o/'2/x0x-single-byte.bin').write_bytes(forced)
(o/'2/x0x-single-byte.elf').write_bytes(elf[:elf_off+rel]+b'\x02'+elf[elf_off+rel+1:])
(o/'2/single-byte.fwsc').write_bytes(pack(forced))
print('one app data byte only',hex(app_off),'DNR3 link epoch retained',ids[0].hex())
