"""Read diagnostic counters out of admitted replay dumps; no timing claims."""
import json,struct,subprocess,sys
from pathlib import Path
root=Path(sys.argv[1])
elf=root/'break-1/x0x.elf'
name='d9_runway_stats'
matched=[l.split() for l in subprocess.check_output(['nm','-S',elf],text=True,stderr=subprocess.DEVNULL).splitlines() if l.endswith(' '+name)]
assert len(matched)==1 and int(matched[0][1],16)==96
off=int(matched[0][0],16)-0x1c00000
labels=['all','undriven','inc1','eligible','eligible_fractional','eligible_calls']
kits=['closed hat','open hat','crash','ride']
points={}
quality={}
for report in root.glob('ms-*/report.json'):
 doc=json.loads(report.read_text())
 assert doc['strict_clock_mhz']==360 and doc['diagnostic_full_tail']
 rows=doc['results']
 if len(rows)!=1: continue
 r=rows[0]
 assert r['load_verified'] and r['seed_intact'] and r['full_drum_tails']
 d=struct.unpack_from('<24I',(report.parent/'shift0/ram.bin').read_bytes(),off)
 assert sum(d)>0
 for a,b,c,e,f,n in (d[i:i+6] for i in range(0,24,6)):
  assert a>=max(b,c)>=e>=f and min(b,c)>=e and n<=e<=256*n
 points[doc['duration_ms']]=d
 quality[doc['duration_ms']]={'onboard_callbacks':r['observed_halves'],'firmware_xruns':r['audio_xruns'],'physical_events':r['physical_events'],'loop_count':r['loop_count']}
def subset(data): return dict(zip(kits,[dict(zip(labels,data[i:i+6])) for i in range(0,24,6)]))
def diff(a,b):
 d=[y-x for x,y in zip(points[a],points[b])]
 assert min(d)>=0
 return subset(d)
print(json.dumps({'scope':'Counts only from instrumented Pro 360 MHz full-tail replays. Do not compare their timing to an uninstrumented build.','duration_ms':{k:subset(d) for k,d in sorted(points.items())},'steady_12000_to_13000_ms':diff(12000,13000) if 12000 in points and 13000 in points else None,'quality':quality},indent=2))
