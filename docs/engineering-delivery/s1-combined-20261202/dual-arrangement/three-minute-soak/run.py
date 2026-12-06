"""Continuous DnBOX performance-control soak on the calibrated Pro runner."""
import gzip, hashlib, json, lzma, os, re, struct, subprocess, sys
from pathlib import Path
w=Path(__file__).resolve().parent
rate=2880000000
period=33423360
start=4500
plan_only='--plan' in sys.argv[1:]
args=[arg for arg in sys.argv[1:] if arg!='--plan']
usage='usage: run.py [--plan] [performance-60|aa|performance-short|performance]'
if len(args)>1 or (args and args[0] not in ('performance-60','aa','performance-short','performance')):
 raise SystemExit(usage)
mode=args[0] if args else 'performance-60'
phase_count={'performance-60':4, 'performance':12}.get(mode,0)
shot=start+15000*phase_count if phase_count else 8500
end=shot
events=[(4400+3*i, bytes((ch,n,88))) for i,n in enumerate((48,52,55,59,62,65)) for ch in (0x91,0x92)]
if mode!='aa':
 for phase in range(phase_count or 1):
  base=start+15000*phase
  for i in range(5 if phase_count else 1):
   t=base+3000*i+50*phase
   bend=(0x20,0x7f,0x55,0x11,0x40)[(phase+i)%5]
   for j in range(2):
    ch=1+j
    events.extend(((t+300+80*j,bytes((0xe0+ch,0x13,bend if not j else 127-bend))),
                   (t+600+80*j,bytes((0xb0+ch,1,(phase*29+23*i+73*j)%128))),
                   (t+900+80*j,bytes((0xb0+ch,64,127 if (phase+i+j)&1 else 0))),
                   (t+1200+80*j,bytes((0x80+ch,65,0))),
                   (t+1250+80*j,bytes((0x90+ch,65,88))),
                   (t+1600+80*j,bytes((0xe0+ch,0,64)))))
 last=shot-250
 events.extend((last+20*j,bytes((0xe1+j,0,51+26*j))) for j in range(2))
 events.extend((last+45+20*j,bytes((0xb1+j,64,127-127*j))) for j in range(2))
events.sort()
tape=';'.join(f'{t}:{msg.hex()}' for t,msg in events)
if plan_only:
 print(json.dumps(dict(mode=mode,window_ms=[start,end],bin_starts_ms=[
     start+15000*i for i in range(phase_count)],events=[(t,m.hex()) for t,m in events])))
 raise SystemExit(0)
r=Path(os.environ['R'])
q=Path(os.environ['STRESS_STAGE'])
elf=Path(os.environ['STRESS_ELF'])
runner=r/'emu/target/release/fm1-live'
sys.path.insert(0,str(r/'src/docs/engineering-delivery/synth-one-realtime-handoff/fixture'))
from dma_score import score_dma_trace
h=lambda b:hashlib.sha256(b).hexdigest()
assert h(elf.read_bytes())=='2c05d9eeee8788c4635182b7fa840e52ba7a93e3a801a3913d1482e68a524482'
assert h(runner.read_bytes())=='4e7f62ad54bdcacf4dbdd4d8384de1c47350565043f39f64b0640bf59ac1277b'
symbols={f[-1]:int(f[0],16) for l in subprocess.check_output([os.environ['DNBOX_NM'],'-nS',elf],text=True).splitlines() if len(f:=l.split())==4}
d=Path(os.environ["STRESS_OUTPUT"]).resolve() if "STRESS_OUTPUT" in os.environ else w/mode
d.mkdir()
(d/'work').mkdir()
flash=lzma.open(q/'flash.bin.xz').read()
(d/'flash.bin').write_bytes(flash)
(d/'input.txt').write_text(tape+'\n')
fds={k:os.memfd_create('dnbox-'+k) for k in ('trace','pcm','ram')}
alias=lambda k:f'/proc/self/fd/{fds[k]}'
dummy=str(d/'dma-stream')
env=dict(os.environ, LD_PRELOAD=str(w/'trace_fd.so'),DNBOX_PRIVATE_TRACE_PATH=dummy,
         DNBOX_PRIVATE_TRACE_FD=str(fds['trace']),FM1_DNBOX_DMA_TRACE=dummy,
         FM1_DNBOX_ABUF=f"{symbols['abuf']:x}",FM1_DNBOX_PCM=alias('pcm'),FM1_DUMPRAM=alias('ram'),
         FM1_NO_SKIP='1',FM1_STRICT='1',FM1_BENCH_KEYS='3550:SEQ PLAY,3600:SEQ PLAY^',FM1_USB_SEND=tape)
with (d/'console.log').open('wb') as out,(d/'stderr.log').open('wb') as err:
 subprocess.run([runner,'--fwsc',q/'run.fwsc','--flash',d/'flash.bin','--mhz','360','--shot',str(shot),'--usb','--lcd-only'],
                env=env,cwd=d,pass_fds=tuple(fds.values()),stdout=out,stderr=err,check=True)
console=(d/'console.log').read_text()
assert 'flash: 0 erases / programs' in console and (d/'flash.bin').read_bytes()==flash
assert not (d/'flash.bin.tmp').exists()
assert not (d/'stderr.log').read_text().strip()
def read(k):return Path(alias(k)).read_bytes()
pcm, ram, trace=map(read,('pcm','ram','trace'))
assert len(ram)==1048576 and len(pcm)%2048==0
score=score_dma_trace(Path(alias('trace')),symbols['abuf'],len(pcm)//2048,include_failed_edges=True)
rows=[json.loads(line) for line in trace.splitlines()]
header,arm=rows[:2]; edges=rows[2:-1]; footer=rows[-1]
assert header['hz']==rate and arm['event']=='dma_epoch' and arm['reason']=='arm'
assert not arm['trace_gap'] and not arm['prior_active_write']
origin=arm['tick']
assert all(x['seq']==i and x['scheduled_tick']==origin+i*period for i,x in enumerate(edges,1))
assert footer['next_scheduled_tick']==origin+(len(edges)+1)*period and footer['tick']>=shot*rate//1000
assert len(edges)==(footer['tick']-origin)//period
bad=set(score['failed_edges'])
bins=[]
if phase_count:
 for i in range(phase_count):
  lo,hi=(start+15000*i)*rate//1000,(start+15000*(i+1))*rate//1000
  a=[x for x in edges if lo<=x['scheduled_tick']<hi]
  assert len(a) in (1292,1293)
  bins.append(dict(phase=i+1,scored=len(a),bad=sum(x['seq'] in bad for x in a),start_ms=start+15000*i))
u32=lambda k,i=0:struct.unpack_from('<I',ram,symbols[k]-0x1c00000+4*i)[0]
assert u32('x0x_dbg')==0x44424731
applied=ram[symbols['perf_ctl']-0x1c00000:symbols['perf_ctl']-0x1c00000+4]
if mode!='aa':
 assert applied==bytes((51,127,77,0)),applied.hex()
 sent=[bytes.fromhex(m) for m in re.findall(r'usb out: +([0-9A-Fa-f ]+)',console)]
 assert sent==[m for _,m in events], (len(sent),len(events))
record=dict(mode=mode,shot_ms=shot,active_ms=end-start if phase_count else None,peak_us=u32('x0x_dbg',2),
 xrun=u32('audio_xruns'),guard=u32('eng_guard_count'),pcm_sha=h(pcm),ram_sha=h(ram),dma_sha=h(trace),
 nor_sha=h(flash),dma={k:v for k,v in score.items() if k!='failed_edges'},phase_bins=bins,
 midi_events=len(events),terminal_bend_damper=applied.hex(),conclusion='terminal controls only; no exhaustive preset coverage')
(d/'result.json').write_text(json.dumps(record,indent=2)+'\n')
# Save compressed independent witness. Retain the original immutable NOR from the stage.
for name, data in [('ram.bin.gz',ram),('dma.jsonl.gz',trace)]:
 with gzip.open(d/name,'wb',compresslevel=5) as f:f.write(data)
(d/'flash.bin').unlink()
print(json.dumps(record),flush=True)
