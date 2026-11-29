#!/usr/bin/env python3
"""Passive observations only. Never calls a clean release from this trace."""
import json, re, struct, subprocess, sys
from pathlib import Path
elf, bare, long, short = map(Path, sys.argv[1:5])
line=next(p.split() for p in subprocess.check_output(['nm','-S',str(elf)],text=True).splitlines() if p.endswith(' x0x_dbg'))
dbg_o=int(line[0],16)-0x1c00000
def state(d): return struct.unpack_from('<13I',(d/'ram.bin').read_bytes(),dbg_o)
def scan(d,ms):
    log=(d/'run.log').read_text()
    assert all(x in log for x in ('skipped 0 cycles','flash: 0 erases / programs',f'work/lcd.ppm at {ms} ms'))
    edges=[int(v) for v in re.findall(r'^half \d+ ms (\d+)$',log,re.M)]
    assert len(edges)>2 and all(a<b for a,b in zip(edges,edges[1:]))
    return edges,(d/'work/audio.raw').read_bytes(),state(d)
l,lr,ld=scan(long,8000); s,sr,sd=scan(short,4600)
for n in ['flash.bin','bench.fwsc','work/audio.raw','ram.bin']:
    assert (bare/n).read_bytes()==(long/n).read_bytes(),n
for n in ['flash.bin','bench.fwsc']:
    assert (bare/n).read_bytes()==(short/n).read_bytes(),n
mw=512*4
def repeats_at(phase):
    return sum(lr[a:a+mw]==lr[a-2*mw:a-mw] and any(lr[a:a+mw])
               for a in range(2*mw+phase*4,len(lr)-mw+1,mw))
rep=[repeats_at(phase) for phase in range(512)]
spacings=[b-a for a,b in zip(l,l[1:])]
print(json.dumps(dict(long_traced_matches_untraced=True,long_edges=len(l),long_completed=ld[1],long_late=ld[5],
                      short_edges=len(s),short_completed=sd[1],short_late=sd[5],
                      short_to_long_pcm_prefix=lr.startswith(sr),short_to_long_edge_prefix=l[:len(s)]==s,
                      min_aligned_repeats=min(rep),max_aligned_repeats=max(rep),
                      edge_cycle_spacing_min=min(spacings),edge_cycle_spacing_max=max(spacings),
                      per_bank_write_coverage=False),indent=2,sort_keys=True))
