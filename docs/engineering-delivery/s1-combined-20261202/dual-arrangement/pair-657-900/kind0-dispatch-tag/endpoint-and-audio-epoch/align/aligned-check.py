#!/usr/bin/env python3
"""Compare the exact same completed callback on two independently healthy Pro runs."""
import hashlib,json,struct,sys
from pathlib import Path
import projector

root=Path(sys.argv[1])
o=Path(__file__).parent
before=projector.compare(root)
assert before['same_complete_dac'] and not before['callback_boundary_admissible']
result={}
states=[]
for cfg,(ref,elf) in projector.EXPECTED.items():
    c=o/f'{cfg}-aligned-state.csv'
    s=c.read_text().splitlines()
    assert len(s)==1
    tag,t,halves,done,preset,arp,kind,status,raw=s[0].split(',')
    assert tag=='dnbox-state-end-v1' and int(done)==672
    assert (int(preset,16)&65535)==826 and (int(arp,16)&255)==0
    assert (int(kind,16),int(status,16))==(2,1)
    at=root/f'{cfg}-pro-p827-chi'
    ordinary=at/ref; run=at/'state-at-return-0-8500'
    artifacts={}
    for f in ('dac.s16le','dma.jsonl','ram.bin','flash.bin'):
        data=(run/f).read_bytes()
        assert data==(ordinary/f).read_bytes(),(cfg,f)
        artifacts[f]=hashlib.sha256(data).hexdigest()
    prefix=bytes.fromhex(raw); assert len(prefix)==1974
    part=bytearray(5344);part[:len(prefix)]=prefix
    struct.pack_into('<I',part,3336,int(preset,16))
    struct.pack_into('<I',part,3720,int(arp,16))
    part[5340:5342]=bytes((2,1))
    st,roots,wet=projector.project(part); states.append(st)
    events=[json.loads(l) for l in (run/'dma.jsonl').read_text().splitlines()]
    edges=[a for a in events if a.get('event')=='dma_edge']
    t=int(t); num=int(halves)
    lo=max((a for a in edges if a['scheduled_tick']<=t),key=lambda a:a['seq'])
    hi=min((a for a in edges if a['scheduled_tick']>t),key=lambda a:a['seq'])
    assert hi['seq']==lo['seq']+1 and hi['covered_bytes']==4096 and not hi['trace_gap']
    assert 0<hi['last_write_tick']<=t<hi['scheduled_tick']
    result[cfg]={'completed_callback':int(done),'emulator_dac_halves':num,'tick':t,
        'bracketing_dma_sequence':[lo['seq'],hi['seq']],
        'preceding_active_fingerprint':lo['active_fingerprint'],
        'next_active_fingerprint':hi['active_fingerprint'],
        'verified_next_bank_last_write_tick':hi['last_write_tick'],
        'partial_state_sha256':hashlib.sha256(projector.encode(st)).hexdigest(),
        'match_same_image_raw_artifact_hashes':artifacts,'roots':roots,'wet':wet,'elf_sha256':elf}
a,b=result.values()
for k in ('completed_callback','emulator_dac_halves','bracketing_dma_sequence','preceding_active_fingerprint','next_active_fingerprint'):
    assert a[k]==b[k],(k,a[k],b[k])
result['scope']='same callback and audio epoch, partial Synth One A semantic state only'
result['verified_partial_state_match']=states[0]==states[1]
print(json.dumps(result,indent=2))
if not result['verified_partial_state_match']:sys.exit(1)
