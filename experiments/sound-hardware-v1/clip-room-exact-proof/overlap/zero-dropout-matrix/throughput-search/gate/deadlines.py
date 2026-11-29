"""Pinned no-skip replay trace supplemental witness; not write coverage."""
import hashlib,json,re,struct,subprocess,sys
from pathlib import Path
elf,baseline,traced=map(Path,sys.argv[1:])
for f in ("ram.bin","work/audio.raw","flash.bin"):
    # Both receipt inputs refer to same original baseline source paths.
    assert (baseline/f).read_bytes()==(traced/f).read_bytes(),f
assert [l.split()[0] for l in (baseline/"inputs.sha256").read_text().splitlines()] == [l.split()[0] for l in (traced/"inputs.sha256").read_text().splitlines()]
ram=(traced/'ram.bin').read_bytes()
raw=(traced/'work/audio.raw').read_bytes()
pcm=struct.unpack('<'+'I'*(len(raw)//4),raw)
events=[(int(t),int(c)) for t,c in re.findall(rb'^half (\d+) ms (\d+)$',(traced/'run.log').read_bytes(),re.M)]
assert len(events)==391 and all(a[1]<b[1] for a,b in zip(events,events[1:]))
prefix=len(pcm)-512*len(events)
assert prefix == 33631
stale=[]
for i in range(2,len(events)):
    start=prefix+i*512
    blk=pcm[start:start+512]
    if any(blk) and blk==pcm[start-1024:start-512]:
        stale.append(dict(ordinal=i,activation_ms=events[i-1][0],retirement_ms=events[i][0],first_frame=start))
syms={m[3]:int(m[1],16)-0x1c00000 for m in re.finditer(r'^([0-9a-f]+) ([0-9a-f]+) \w (\w+)$',subprocess.check_output(['nm','-S',str(elf)],text=True),re.M)}
u=lambda n,f:struct.unpack_from('<'+f,ram,syms[n])
xrun,=u('audio_xruns','I')
sig,completed,peak,_,in_render,late=u('x0x_dbg','6I')
assert sig==0x44424731 and xrun==late
print(json.dumps(dict(completed=completed,peak_us=peak,in_render=in_render,audio_xruns=xrun,parity_late=late,
    trace_flips=len(events),prefix=prefix,nonzero_identical_retired_bank_spans=len(stale),
    first_full_stale=stale[0] if stale else None,stale_before_first_note=sum(x['activation_ms']<4400 for x in stale),
    stale_spans=stale,ram_and_pcm_and_flash_byte_identical=True,pcm_sha256=hashlib.sha256(raw).hexdigest()),indent=2))
