from pathlib import Path
import hashlib,json,re,struct,sys
from dma_score import score_dma_trace
p,q=map(Path,sys.argv[1:3])
idle=len(sys.argv)>3
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
log=(p/'run.log').read_text()
assert 'usb: Configured' in log and 'flash: 0 erases / programs' in log
assert sha(p/'flash.bin')==(p/'original.sha').read_text().split()[0]
midi=[l.replace(' ','').lower() for l in re.findall(r'usb out: +([0-9A-Fa-f ]+)',log)]
assert midi==[m for _,m in json.loads((p/"plan.json").read_text())["events"]]
sy={a[-1]:int(a[0],16) for l in (p/'symbols').read_text().splitlines() if len(a:=l.split())==3}
pcm=(p/'pcm.raw').stat().st_size
ram=(p/'ram').read_bytes()
assert pcm%2048==0 and len(ram)==0x100000
def u32(k,off=0):return struct.unpack_from('<I',ram,sy[k]+off-0x1c00000)[0]
assert u32('x0x_dbg')==0x44424731
score=score_dma_trace(p/'dma.jsonl',sy['abuf'],pcm//2048)
assert score['dma_scored_halves']> (400 if idle else 600)
base,load,limit=[sy[k] for k in ('_s1_hot_start','_s1_hot_load','_s1_hot_limit')]
delta=u32('s1_hot_delta')
assert delta==(base-load)&0xffffffff and delta and u32('fm1_delay_code_delta')==0
expected=(q/'exact-patched.bin').read_bytes()
offset=base-0x1c00000
assert len(expected)==limit-base and ram[offset:offset+len(expected)]==expected
r=dict(**score,peak_us=u32('x0x_dbg',8),guard=u32('eng_guard_count'),xruns=u32('audio_xruns'),
    s1_hot_delta=hex(delta),permanent_copy_bytes=len(expected),pcm_sha256=sha(p/'pcm.raw'),ram_sha256=sha(p/'ram'),package_sha256=sha(p/'run.fwsc'))
if idle:assert r['dma_refill_verified'] and r['guard']==0 and r['xruns']==0
print(json.dumps(r,indent=2))
