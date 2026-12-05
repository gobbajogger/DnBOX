"""Read the six instrument voices after native layout checks; no writes."""
from pathlib import Path
import subprocess as sp, struct, os, sys, json
elf,layout,envlayout,ramfile=sys.argv[1:]
syms={x[3]:(int(x[0],16)-0x1c00000,int(x[1],16)) for l in sp.check_output([os.environ["DNBOX_NM"],"-S",elf],text=True).splitlines() if len(x:=l.split())==4}
part,kind,status,arp,prog,params,voices,pool,gate,root,stage,vsz,*_=struct.unpack("<17I",Path(layout).read_bytes())
ea,ef,g,rt,st,fold,size,mode,ey,coef,prev=struct.unpack("<11I",Path(envlayout).read_bytes())
assert (gate,root,stage,vsz)==(g,rt,st,size)
a,sz=syms["original_bass"]; assert sz==part*2
ram=Path(ramfile).read_bytes()[a:a+part]
program=1+struct.unpack_from("<H",ram,prog)[0]
def extract(v,q):
 return dict(y=struct.unpack_from("<f",v,q+ey)[0],a=struct.unpack_from("<f",v,q+coef)[0],gate=struct.unpack_from("<f",v,q+prev)[0],mode=v[q+mode])
out=[]
for i in range(6):
 v=ram[voices+i*vsz:voices+(i+1)*vsz]
 out.append(dict(root=v[root],stage=v[stage],amp=extract(v,ea),filter=extract(v,ef),fold=struct.unpack_from("<I",v,fold)[0]))
print(json.dumps(dict(program=program,voices=out),sort_keys=True))
