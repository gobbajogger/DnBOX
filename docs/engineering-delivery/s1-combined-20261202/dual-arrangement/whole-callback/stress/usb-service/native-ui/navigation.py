"""Independent UI navigation acceptance indicator for pinned Pro native image."""
import ast
import hashlib
import json
import sys

PAGE=(('PARA',5030,1),('FX',5500,3),('SEQ',5970,8),
      ('PARA',6440,1),('FX',6910,3),('SEQ',7380,8))
TICK_MS=2_880_000
UI_ADDR=0x01c4824c
HEAD=b'P6\n240 240\n255\n'
def key_tape():
    return "3550:SEQ PLAY,3600:SEQ PLAY^,"+",".join(f"{t}:{k},{t+60}:{k}^" for k,t,_ in PAGE)
def read_exact(f,n):
    b=f.read(n)
    if len(b)!=n:raise ValueError("truncated framebuffer frame")
    return b
def ppm_records(f):
    i=0
    targets={int((t+240)//16):ix for ix,(_,t,_) in enumerate(PAGE)}
    while True:
        b=f.read(1)
        if not b:break
        if b+read_exact(f,len(HEAD)-1)!=HEAD:raise ValueError("wrong LCD framebuffer dimensions")
        rgb=read_exact(f,240*240*3)
        if i in targets:
            # Upper title/control region, intentionally not a raw full frame.
            region=rgb[:240*3*40]
            yield dict(i=i,tape_index=targets[i],window_nominal_ms=i*16,
                crop_sha256=hashlib.sha256(region).hexdigest(),pixel_colors=len(set(zip(region[::3],region[1::3],region[2::3]))))
        i+=1
def view_records(lines):
    for l in lines:
        if not l.startswith('dnbox-stage '):continue
        _,tick,addr,_,raw=l.split(maxsplit=4)
        if int(addr,16)!=UI_ADDR:continue
        a=ast.literal_eval(raw)
        if len(a)!=1:raise ValueError("wrong UI monitor")
        yield int(tick),int(a[0])
def accept(records,crops):
    o=[]
    if len(crops)!=len(PAGE):raise ValueError("missing requested sampled LCD frame")
    for i,((key,t,view),c) in enumerate(zip(PAGE,crops)):
        # Include frames only after a native applied view within that input's window.
        q=[(tick,v) for tick,v in records if t*TICK_MS<=tick<=c["window_nominal_ms"]*TICK_MS]
        if c["tape_index"]!=i or not q or q[-1][1]!=view or c["pixel_colors"]<2:
            raise ValueError(f"no applied {key} with nonblank captured LCD")
        o.append(dict(key=key,input_ms=t,view=view,applied_view_tick=q[-1][0],**c))
    if len({x['crop_sha256'] for x in o})<3:raise ValueError("display did not show distinct changes")
    return dict(scope="native-applied-ui-navigation-with-frame-crops",changes=o)
if __name__=='__main__':
    m=sys.argv[1]
    if m=='keys': print(key_tape())
    elif m=='crop':print(json.dumps(list(ppm_records(sys.stdin.buffer)),indent=2))
    elif m=='verify':
        with open(sys.argv[2]) as f:records=list(view_records(f))
        with open(sys.argv[3]) as f:print(json.dumps(accept(records,json.load(f)),indent=2))
    else:raise SystemExit(2)
