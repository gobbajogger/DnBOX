#!/usr/bin/env python3
import bisect, collections, json, re, subprocess, sys
from pathlib import Path
elf, base, *runs=map(Path,sys.argv[1:])
syms=sorted((int(a,16),int(l,16),n) for a,l,t,n in (s.split() for s in subprocess.check_output(['nm','-nS',str(elf)],text=True).splitlines() if len(s.split())==4) if t in 'tT' and int(l,16)>0)
starts=[x[0] for x in syms]
ctl_len=61552  # exact pinned controller image size
b=json.loads((base/'receipt.json').read_text())
results={}
for p in runs:
    r=json.loads((p/'receipt.json').read_text())
    assert all(r[k]==b[k] for k in ('raw_frames','raw_sha256','halves','parity_late','stale_spans','midi_notes','synth_gates','worker_gave_up'))
    log=(p/'run.log').read_text()
    assert 'usb in:  fa' in log and log.count('usb in:  f8')>=20
    groups=collections.defaultdict(collections.Counter)
    for line in (p/'pc.txt').read_text().splitlines():
        core, pc, count = line.split()
        if core not in ('0','1'):continue
        addr=int(pc,16); i=bisect.bisect_right(starts,addr)-1
        n=syms[i][2] if i>=0 and addr<syms[i][0]+syms[i][1] else '(unmapped)'
        if 0x02087000 <= addr < 0x02087000 + ctl_len:
            n='Bluetooth controller XIP'
        groups[core][n]+=int(count)
    results[p.name]={'peak_delta_us':r['peak_us']-b['peak_us'],'cadence_match':True,'pcm_match':True,'cores':{k:{'count':v.total(),'top':v.most_common(24)} for k,v in groups.items()}}
print(json.dumps(results,indent=2))
