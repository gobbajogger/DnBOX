#!/usr/bin/env python3
"""Read the independent witness for the matched one-synth/Chicago parity control."""
from pathlib import Path
import hashlib,json,re,struct,sys
from dma_score import score_dma_trace
root=Path(sys.argv[1])
def check(p):
    def sha(k):return hashlib.sha256((p/k).read_bytes()).hexdigest()
    log=(p/'run.log').read_text()
    actual=[l.replace(' ','').lower() for l in re.findall(r'usb out: +([0-9A-Fa-f ]+)',log)]
    assert actual==['913058','913458','913758','913b58','913e58','914158']
    assert 'flash: 0 erases / programs' in log
    assert (p/'original.sha').read_text().split()[0]==sha('flash.bin')
    sy={a[-1]:int(a[0],16) for l in (p/'symbols').read_text().splitlines() if len(a:=l.split())==3}
    pcm=(p/'pcm.raw').stat().st_size
    ram=(p/'ram').read_bytes()
    assert pcm%2048==0 and len(ram)==0x100000
    def u32(k,off=0): return struct.unpack_from('<I',ram,sy[k]+off-0x1c00000)[0]
    assert u32('x0x_dbg')==0x44424731
    return dict(peak_us=u32('x0x_dbg',8),guard=u32('eng_guard_count'),xruns=u32('audio_xruns'),pcm=sha('pcm.raw'),
        **score_dma_trace(p/'dma.jsonl',sy['abuf'],pcm//2048))
a,b=[check(root/(v+'-900-chi')) for v in ('stack','all-sram')]
print(json.dumps(dict(base=a,stack=b,pcm_exact=a['pcm']==b['pcm'],clean=all(r['guard']==r['xruns']==r['dma_failed_edge_count']==0 for r in (a,b))),indent=2))
