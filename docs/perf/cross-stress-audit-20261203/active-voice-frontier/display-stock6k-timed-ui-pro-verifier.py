"""Compare strict LCD-active Pro controls, without declaring unequal input timing audio parity."""
from pathlib import Path
import gzip,hashlib,json,re,sys
p=Path(sys.argv[1]); out={}
for side in ('baseline','stock6k'):
 d=p/f'ui-nav-{side}'; s=json.loads((d/'score.json').read_text()); c=(d/'run/console.log').read_text(); l=gzip.decompress((d/'run/run.log.gz').read_bytes()).decode().splitlines()
 m=re.search(r'LCD: on the wire (\d+)% of the run \((\d+) ms of (\d+) ms\)',c); assert m
 frames=[(int(t),int(n)) for row in l if (z:=re.match(r'dnbox-stage (\d+) 1c7c0f4 0 \[(\d+)\]$',row)) for t,n in [z.groups()]]
 assert len(frames)>20 and all(b==a+1 for (_,a),(_,b) in zip(frames,frames[1:]))
 usb=[x for x in l if x.startswith('dnbox-usb-fixed-final,')]
 assert len(usb)==1 and usb[0].endswith(',6,6,0,0')
 assert 'flash: 0 erases / programs' in c
 out[side]={'score':s,'lcd_wire_ms':int(m[2]),'duration_ms':int(m[3]),'ui_frames':len(frames),'ui_frame_terminal_counter':frames[-1][1],
            'transport_start_console_lines':[l for l in c.splitlines() if re.search(r'usb in:\s+fa\b',l,re.I)],
            'fixed_host_tape_summary':usb[0]}
a,b=(out[k]['score'] for k in ('baseline','stock6k')); assert all(a[k]==b[k] for k in ('input','project_regions','cadence'))
print(json.dumps(dict(results=out,same_pcm=a['pcm']==b['pcm'],both_clean=all(m['xrun']==m['guard']==m['dma']['dma_failed_edge_count']==0 for m in (a,b))),indent=2))
