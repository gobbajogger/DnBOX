"""Passive pro/elite wet-engine end-of-shot witness. Never reports timing pass."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import subprocess

RAM = 0x01C00000
FIELDS = ('magic part_size arena native_spare owner_spare sr cur target pool bytes spare dec mono dk '
          'lines line_size line_buf line_len line_w rm re rst rln rw rbn fb rk r1 d1 '
          'dlt dlon dlmix rvon rvmix room_a room_b room_c room_d room_bytes arena_bytes room_dec '
          'room_l0 room_l1 room_l2 room_l3').split()
def digest(data): return hashlib.sha256(data).hexdigest()
def f32(v): return struct.unpack('<f',struct.pack('<f',v))[0]
def check(condition,reason):
    if not condition: raise ValueError(reason)
def symbols(elf):
    out = subprocess.check_output(['nm','-S',elf],text=True,stderr=subprocess.DEVNULL)
    return {p[3]:(int(p[0],16),int(p[1],16)) for line in out.splitlines() if len(p:=line.split())==4}
def smapping(elf,data,syms):
    addr,count=syms['s1c_smap']
    check(count==150,'wrong smoothed map size')
    text=subprocess.check_output(['readelf','-SW',elf],text=True)
    section=re.search(r'\]\s+\.text\s+PROGBITS\s+([0-9a-f]+)\s+([0-9a-f]+)\s+([0-9a-f]+)',text)
    check(section is not None,'missing ELF .text')
    base,offset,size=(int(x,16) for x in section.groups())
    check(base<=addr and addr+count<=base+size,'map outside ELF .text')
    return struct.unpack_from('<150b',data,offset+addr-base)

def score(a,d,base,sm):
    def member(fmt,field,shift=0):
        return struct.unpack_from('<'+fmt,d,base-RAM+a[field]+shift)[0]
    def region(addr,length):
        check(addr>=RAM and length>=0 and addr+length<=RAM+len(d),'RAM address out of bounds')
        return d[addr-RAM:addr-RAM+length]
    sr=member('f','sr')
    check(sr==44100.0,'not the 44.1 kHz scene')
    def values(param):
        i=a[param]
        t=member('f','target',4*i)
        c=member('f','cur',4*sm[i]) if sm[i]>=0 else t
        check(math.isfinite(c) and math.isfinite(t),f'nonfinite {param}')
        return c,t
    time,target_time=values('dlt')
    dlon,_=values('dlon'); dlmix,_=values('dlmix')
    rvon,_=values('rvon'); rvmix,_=values('rvmix')
    check(time>0 and target_time>0 and min(dlon,dlmix,rvon,rvmix)>0,'wet mix or delay tap inactive')
    dec,mono,dk=(member('i',k) for k in ('dec','mono','dk'))
    check(0<dec<=4095 and mono in (0,1) and 0<=dk<dec,'inactive or invalid decimator')
    arena,pool,spare,native=(member('I',k) for k in ('arena','pool','spare','owner_spare'))
    cap=member('i','bytes')
    check(cap==a['arena_bytes']-a['room_bytes']>0,'unexpected metadata or delay capacity')
    check(arena%2==0,'unaligned arena')
    region(arena,a['arena_bytes'])
    bank0,bank1=arena+a['room_bytes'],base+a['native_spare']
    check(native==bank1,'fixture lost the original owner delay loan')
    check({pool,spare}=={bank0,bank1} and abs(pool-spare)>=cap,'delay banks do not match the live owner')
    region(pool,cap); region(spare,cap)
    lines=[]
    ab=pool
    for i in range(4):
        pos=a['lines']+i*a['line_size']
        addr,n,w=(struct.unpack_from('<'+fmt,d,base-RAM+pos+a[k])[0]
            for fmt,k in [('I','line_buf'),('i','line_len'),('i','line_w')])
        active = i in (0,3) or (i==1 and not mono)
        if active:
            check(addr==ab and n>=16 and n%16==0 and 0<=w<n and addr+2*n<=pool+cap,
                  f'invalid layout for live delay line {i}')
            words=struct.unpack('<'+'H'*n,region(addr,2*n))
            nonzero=sum(bool(x&0x7fff) for x in words)
            check(nonzero>0,f'no native history in live delay line {i}')
            ab+=2*n
        else:
            check(addr==0,f'inactive delay line {i} owns storage')
            nonzero=0
        lines.append(dict(length=n,write_cursor=w,nonzero_words=nonzero))
    long_max=(lines[0]['length']-1)*dec
    short_max=(lines[3]['length']-1)*dec
    frames=f32(time*sr); goal_frames=f32(target_time*sr)
    for v in (frames,goal_frames):
        check(f32(2*v)<long_max and v<short_max,'live/pending delay tap exceeds dly_fits')
    check(mono or lines[1]['length']==lines[0]['length'],'right long tap coverage differs')
    room=[]
    rbase=member('I','rm')
    offs=[a[k] for k in ('room_a','room_b','room_c','room_d')]
    total=sum(offs)
    check(rbase==arena and member('I','re')==arena+total and member('I','rst')==arena+total+total//16,
          'Room lines do not point into their native arena')
    check(a['room_bytes']==total+total//16+128,'unexpected Room BFP geometry')
    maddr=rbase
    for i in range(4):
        n=member('i','rln',4*i); w=member('i','rw',4*i); staged=member('B','rbn',i)
        want=int(f32(f32(a[f'room_l{i}']*sr)/48000.0))
        check(n==want and 0<=w<n and 0<=staged<16 and n<=offs[i],'invalid Room geometry')
        nonzero=sum(bool(x) for x in region(maddr,offs[i]))
        check(nonzero>0,f'Room line {i} has no live history')
        room.append(dict(length=n,write_cursor=w,block_fill=staged,nonzero_mantissas=nonzero))
        maddr+=offs[i]
    rk=member('i','rk'); fb=member('f','fb')
    room_wet=[member('f','r1',4*k) for k in range(2)]
    delay_wet=[member('f','d1',4*k) for k in range(2)]
    check(0<=rk<a['room_dec'] and 0<=fb<=1 and all(map(math.isfinite,room_wet+delay_wet)),
          'invalid Room/Delay wet state')
    check(any(room_wet),'no active Room output in this shot')
    return dict(samplerate=sr,delay=dict(mono=bool(mono),stride=dec,phase=dk,allocated=cap,
        period_sec=time,target_sec=target_time,frames=frames,long_max_frames=long_max,
        short_max_frames=short_max,lines=lines,wet_return=delay_wet,mix=dlmix,enabled=dlon),
        room=dict(decimation=a['room_dec'],phase=rk,feedback=fb,lines=room,wet_return=room_wet,mix=rvmix,enabled=rvon))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('layout','elf','replay'): p.add_argument(name,type=Path)
    p.add_argument('--offset',type=int,default=0)
    x=p.parse_args()
    a=dict(zip(FIELDS,struct.unpack('<'+'I'*len(FIELDS),x.layout.read_bytes())))
    check(a['magic']==0x57455431,'unknown layout ABI')
    report=json.loads((x.replay/'report.json').read_text())
    row=next(r for r in report['results'] if r['offset_ms']==x.offset)
    check(row['load_verified'] and row['synthone_pack_program']==517,'expected wet preset/load not verified')
    e=x.elf.read_bytes()
    check(digest(e)==report['inputs']['elf_sha256'],'ELF does not match replay')
    syms=symbols(x.elf)
    addr,count=syms['original_bass']
    check(count==a['part_size']*2,'layout does not match native owner symbol')
    owner=report['inputs']['s1_owner']
    check(owner in ('a','b'),'unexpected Synth One lane')
    dump=(x.replay/f'shift{x.offset}'/'ram.bin').read_bytes()
    state=score(a,dump,addr+(owner=='b')*a['part_size'],smapping(x.elf,e,syms))
    print(json.dumps(dict(scope='Active wet layout and populated history at a passive stop only',
        elf_sha256=digest(e),ram_sha256=digest(dump),layout_sha256=digest(x.layout.read_bytes()),
        duration_ms=report['duration_ms'],offset_ms=x.offset,observed_halves=row['observed_halves'],**state),
        indent=2,allow_nan=False))
if __name__=='__main__': main()
