from pathlib import Path
import sys,os,subprocess
c=Path(__file__).resolve().parent
sys.path.insert(0,str(c/'tools')); import fm1pkg_make as m
m.set_board('smk37')
m.SDK=Path(os.environ['AC79_SDK'])
model=sys.argv[1]
def package(model,bad):
    tag='smk37' if model=='pro' else 'smk37-elite'
    p=c/f'build/nightly-direct-{model}'/tag
    app=bytearray((p/'x0x.bin').read_bytes())
    if bad:
        nms=subprocess.check_output([os.environ['DNBOX_NM'],'-nS',p/'x0x.elf'],text=True)
        pos=next(int(x.split()[0],16) for x in nms.splitlines() if x.split()[-1:] == ['_boot_data_pack'])-0x02000120
        app[pos+2]^=1 # stale inner CRC only; outer package is freshly generated.
    f=m.flash_image(bytes(app),m.KEY,(p/'fittab.img').read_bytes(),app_tail=(p/'app-tail.bin').read_bytes())
    ota=(p/'loader/ota.bin').read_bytes()
    product=f"SMK-37 {'Pro' if model=='pro' else 'Elite'}_900"
    return m.ufw(f,ota,product,xdata=(p/'xdata.img').read_bytes(),fdata=(p/'fdata.img').read_bytes())
base=c/'build/nightly-direct-pro/x0x-smk37.fwsc'
assert package('pro',False)==base.read_bytes(), 'reproducer must match complete Pro package'
Path(sys.argv[2]).write_bytes(package(model,len(sys.argv)>3))
