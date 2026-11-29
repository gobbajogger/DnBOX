"""Passive stock-run evidence: both real kit renderers ran after all six notes."""
import json, math, re, struct, subprocess, sys
from pathlib import Path
p=Path(__file__).parent
elf,out=map(Path,sys.argv[1:3])
nw=subprocess.check_output(['nm','-S',str(elf)],text=True)
syms={m[4]:(int(m[1],16)-0x01c00000,int(m[2],16)) for m in re.finditer(r'^([a-f0-9]+) ([a-f0-9]+) (\w) (\w+)$',nw,re.M)}
ram=(out/'ram.bin').read_bytes()
def loc(n,l):
    a,sz=syms[n]
    assert sz==l and 0<=a<=len(ram)-l,(n,a,sz)
    return a
def u(fmt,a):
    return struct.unpack_from('<'+fmt,ram,a)
text=(p/'layout.s').read_text().split('\ndrum_layout:',1)[1].split('.size',1)[0]
s8,s9,bd_a,bd_f,t8_a,t8_f,t8_n,t9_m,t9_p,t9_n,sm_p,sm_a,sm_n=map(int,re.findall(r'\.long\s+(\d+)',text))
a,b=loc('d808',s8),loc('d909',s9)
times=u('22I',loc('eng_hit_ms',88))
steps=u('22B',loc('eng_hit_step',22))
seqsteps=u('5B',loc('eng_step',5))
hits=[]
for kit in range(2):
    matched=[]
    for v in range(11):
        t=times[11*kit+v]
        st=steps[11*kit+v]
        if 4415<t<=5301 and t&1 and v in (st%11,(st+5)%11) and st<=seqsteps[kit]<16:
            matched.append(dict(voice=v,step=st,ms=t))
    assert len(matched)>=2 and len({m['step'] for m in matched})>=2,(kit,matched)
    hits.append(matched)
frame,=u('I',loc('d8_frame',4))
frames=u('13I',loc('d8_trigger_frame',52))
assert all(0<frames[m['voice']]<frame for m in hits[1])
d8=[u('B',a+bd_a)+u('f',a+bd_f)]+[u('B',a+t8_a+i*t8_n)+u('f',a+t8_f+i*t8_n) for i in range(3)]
d9t=[u('i',b+t9_m+i*t9_n)+u('I',b+t9_p+i*t9_n) for i in range(3)]
d9s=[u('i',b+sm_a+i*sm_n)+u('I',b+sm_p+i*sm_n) for i in range(4)]
assert any(active==1 and math.isfinite(fb) and fb!=0 for active,fb in d8),d8
assert any(mute>0 and phase not in (0,0x40000000) for mute,phase in d9t),d9t
assert any(active==1 and pos>0 for active,pos in d9s),d9s
print(json.dumps(dict(hits_909=hits[0],hits_808=hits[1],steps=seqsteps,d8_rendered_frames=frame,d8_hit_frames=frames,d8_bd_tom=d8,d9_toms=d9t,d9_sample=d9s),sort_keys=True))
