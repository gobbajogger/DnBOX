#!/usr/bin/env python3
"""Diagnostic, not a substitute for DMA completeness or repeated offset gate."""
from pathlib import Path
import hashlib,json,math,re,struct,subprocess,sys
elf,layout,d=map(Path,sys.argv[1:4])
ns,rkind,rstatus,factory,target,delay,room,roots,vs,key,cu,cc,note,bs,run,trigger,st,cur,voices,vsz,on,pos,idx,s0,snap,bks,bkn=map(int,re.findall(r'\.long\s+(\d+)',layout.read_text()))
syms={}
for line in subprocess.check_output(['nm','-S',str(elf)],text=True).splitlines():
    if len(p:=line.split())==4: syms[p[3]]=int(p[0],16),int(p[1],16)
ram=(d/'ram.bin').read_bytes()
def get(fmt,a): return struct.unpack_from('<'+fmt,ram,a)
def loc(n,l):
    a,z=syms[n]; a-=0x1c00000
    assert z==l and a>=0 and a+l<=len(ram),(n,a,z,l)
    return a
raw=(d/'work/audio.raw').read_bytes()
assert len(raw)==4*352941,len(raw)
p=[x[0] for x in struct.iter_unpack('<I',raw)]
log=(d/'run.log').read_text()
assert all(q in log for q in ('skipped 0 cycles','work/lcd.ppm at 8000 ms','flash: 0 erases / programs'))
assert [int(g,16) for g in re.findall(r'usb out: 91 ([0-9a-f]{2}) 58',log)]==[48,52,55,59,62,65]
f=loc('x0x_dbg',52); dbg=get('13I',f)
assert dbg[0]==0x44424731
son=loc('original_bass',2*ns); ch=son+ns
kinds=[[ram[a+rkind],ram[a+rstatus]] for a in (son,ch)]
assert kinds==[[2,1],[0,1]],kinds
program,=get('H',son+factory); assert program==517,program
gates=[list(ram[son+roots+j*vs:son+roots+j*vs+2]) for j in range(6)]
assert gates==[[i,1] for i in [48,52,55,59,62,65]],gates
t={k:get('f',son+target+i*4)[0] for k,i in dict(RVON=37,RVMIX=40,DLON=41,DLMIX=44,ARP=62).items()}
sdl,srv=get('2f',son+delay),get('2f',son+room)
assert t['RVON']>0 and t['RVMIX']>0 and t['DLON']>0 and t['DLMIX']>0,t
result=dict(peak_us=dbg[2],late=dbg[5],halves=dbg[1],in_render=dbg[4],
            xruns=get('I',loc('audio_xruns',4))[0],frames=len(p),pcm_sha256=hashlib.sha256(raw).hexdigest(),
            kinds=kinds,factory=program+1,gates=gates,targets=t,delay=sdl,room=srv,
            wet_state_witness=all(map(math.isfinite,sdl+srv)) and bool(any(sdl) and any(srv)))
rc=loc('brk',bs)
chic=dict(held={i:ram[ch+key+i] for i in [60,63,66]},control_updates=get('I',ch+cu)[0],
          sample_counter=get('I',ch+cc)[0],raw_note=get('i',ch+note)[0])
bv=rc+voices+ram[rc+cur]*vsz
ptr=get('I',bv+snap)[0]-0x1c00000
nb=get('I',ptr+bkn)[0] if ptr>=0 and ptr+bks<=len(ram) else 0
brk=dict(running=ram[rc+run],trigger_count=get('i',rc+trigger)[0],st_trigs=get('I',rc+st)[0],
         on=ram[bv+on],source_position=get('I',bv+pos)[0],decoder_index=get('i',bv+idx)[0],samples=get('2f',bv+s0),length=nb)
hs=get('22I',loc('eng_hit_ms',88))
kit_hits=[sum(4415<t<8001 for t in hs[i:i+11]) for i in (0,11)]
result.update(chicago=chic,break_voice=brk,post_note_kit_rows=kit_hits,
              all_parts_state_witness=chic['raw_note'] in [60,63,66] and chic['control_updates']>0 and brk['running']==1 and brk['st_trigs']>0 and brk['on']==1 and brk['length']==88200 and brk['source_position']>0 and min(kit_hits)>=2)
spans=[]
start=None
for i in range(1024,len(p)+1):
    same=i<len(p) and p[i]==p[i-1024]
    if same:
        if start is None: start=i
    elif start is not None:
        if i-start>=512 and any(p[start:i]): spans.append((start,i))
        start=None
result['stale_spans']=len(spans)
result['stale_frames']=sum(b-a for a,b in spans)
result['timing_pass']=False  # bounded diagnostic; requires independent full bank / offset checks
print(json.dumps(result,sort_keys=True))
