#!/usr/bin/env python3
"""Score a stock forced-wet manifest replay, independent of the emulator's own counters."""
import json,os,struct,subprocess,sys
from pathlib import Path
from hashlib import sha256
from bank_load import NOTES,first_full
from bank_clock import DMA_PERIOD,expected_flips
from bank_series import SERIES,RUNNERS,capture_key
root=Path(__file__).resolve().parent
docs=root/'draft/docs/engineering-delivery'
sys.path[:0]=[str(docs/'native-ble-prototype/integrated-good'),
             str(docs/'s1-combined-20261202/dual-arrangement/dsp-followup/release-matrix')]
from dma_score import score_dma_trace
from native_load_profiles import verify_project_seed

def select_artifacts(p,q,model,arm,series="legacy"):
    if arm is not None and series!='legacy':
        raise ValueError('the pinned comparison has its own evidence namespace')
    orientation=os.environ['DNBOX_MAX_STRESS_ORIENTATION']
    assert orientation in ('A-B','B-A') and p==q==637
    ordinary=root/f'bank-max-stress-{model}-{orientation}'
    if arm is None and model=='elite':
        return (ordinary,root/'stock-elite/smk37-elite/x0x.elf',
            'de79f6736422b6e25736062d9df0267f1ff33c8067684cb4e4bd1e7da8e42f57',
            '969777deee7961e5815d4d165ededd14d700f5cb55742eba8cdd4437e77a83af')
    if arm is not None and (model!='pro' or sorted((p,q))!=[303,649] or arm not in ('stock','candidate')):
        raise ValueError('corrected-reference images are pinned only for the Pro 303/649 comparison')
    if model!='pro':
        raise ValueError('unsupported board')
    if arm=='candidate':
        return (root/f'bank-peer-reference-{arm}-{p}-{q}',root/'candidate-pro/smk37/x0x.elf',
            '2beef86e83a069ee334869eee77bd817e915e6a6d3fb8ccaa13b383c9dfc88d8',
            '8aa84e321f1f05d5a802aea49257490c65a4c28641525e0288c65f229961ea8b')
    return ((root/f'bank-peer-reference-stock-{p}-{q}' if arm else ordinary),
        root/'stock-pro/smk37/x0x.elf','2f2783bfefcd60ca7f96fa760d2ca8bdd564785bfe04903f9e399c49b23ebe69',
        'f42f3fce6a5d631d5fa00cbff6d437c242f8f6a35fab132bb547882dc962eeb7')

def measure(p,q,model="pro",arm=None,series="legacy"):
    d,elf,elf_digest,fw_digest=select_artifacts(p,q,model,arm,series)
    orientation=os.environ['DNBOX_MAX_STRESS_ORIENTATION']
    fixture=root/f'max-stress-test/S1-STRESS-MAX-{orientation}.objects'
    stager=d/'stage.txt'
    stage=stager.read_text().split()
    hash_file=lambda f:sha256(f.read_bytes()).hexdigest()
    assert hash_file(elf)==elf_digest and hash_file(d/'run.fwsc')==fw_digest
    assert hash_file(root/'fixture/s1-906.pack')=='d5e003e878ab46d6051d6cff16be557fbdfde7fccaa9255e4217bb5ffb51fa43'
    assert stage[2:]==['ctl','a334208b51f62bc7231ebb76a6de0dfa260033d7f7316e5b92053c540bc1d984',
                      'project',hash_file(fixture),'input',hash_file(d/'flash.bin')]
    verify_project_seed(fixture.read_bytes(),(d/'flash.bin').read_bytes())
    log=(d/'run.log').read_text();assert 'flash: 0 erases / programs' in log
    ram=(d/'ram').read_bytes()
    symbols={}
    for raw in subprocess.check_output(['readelf','-sW',elf],text=True).splitlines():
        row=raw.split()
        if len(row)==8 and row[0].endswith(':') and row[3]=='OBJECT':
            symbols[row[7]]=(int(row[1],16)-0x1c00000,int(row[2],0))
    def region(name, num_bytes):
        off,size=symbols[name];assert size==num_bytes and 0<=off<=len(ram)-size
        return ram[off:off+size]

    layout=struct.unpack('<15I',(root/'fixture/native-layout.bin').read_bytes())
    part,kind,status,arp,prog,pars,voices,gate,note,state,vs,*fx=layout
    assert part==5344 and vs==184 and prog==0xd10 and voices==0x348
    arena=region('original_bass',2*part)
    term=[]
    for i,k in enumerate((p,q)):
        b=arena[i*part:(i+1)*part]
        assert (b[kind],b[status],b[arp],1+struct.unpack_from('<H',b,prog)[0])==(2,1,0,k)
        effects=[struct.unpack_from('<f',b,pars+4*f)[0] for f in fx]
        notes=[b[voices+j*vs+note] for j in range(6)
               if b[voices+j*vs+state] and struct.unpack_from('<f',b,voices+j*vs+gate)[0]>0]
        assert tuple(sorted(notes))==NOTES and min(effects)>0,(k,effects,notes)
        term.append(dict(program=k,roots=sorted(notes),fx=effects))

    log_file=root/f'max-stress-test/{orientation}.log'
    targets={}
    for l in log_file.read_text().splitlines():
        if l.startswith('max-stress-reload,'):
            _,lane,pid,pos,v=l.split(',')
            targets[int(lane),int(pid)]=float.fromhex(v)
    assert len(targets)==128
    for (lane,pid),want in targets.items():
        off=lane*part+pars+4*pid
        got=struct.unpack_from('<f',arena,off)[0]
        assert struct.pack('<f',got)==struct.pack('<f',want),(lane,pid,got,want)
    hits=struct.unpack('<22I',region('eng_hit_ms',88))
    peaks=struct.unpack('<5H',region('eng_peak',10))
    loops,=struct.unpack('<I',region('nloops',4))
    assert loops==5 and all(peaks) and all(hits)
    a=(d/'pcm.raw').stat().st_size; assert a%2048==0
    dma=score_dma_trace(d/'dma.jsonl',0x01c484cc,a//2048,include_failed_edges=True)
    raw=list(map(json.loads,(d/'dma.jsonl').read_text().splitlines()))
    epoch=[r for r in raw if r['event']=='dma_epoch']; assert len(epoch)==1
    flips=[r for r in raw if r['event']=='dma_edge']
    due=expected_flips(epoch[0]['tick'],raw[-1]['tick'])
    assert len(flips)==due and dma['dma_scored_halves']==due-2
    assert all(r['seq']==i and r['scheduled_tick']==epoch[0]['tick']+i*DMA_PERIOD for i,r in enumerate(flips,1))
    assert raw[-1]['next_scheduled_tick']==epoch[0]['tick']+(due+1)*DMA_PERIOD
    calls=[]
    for line in log.splitlines():
        if line.startswith('dnbox-callback,'):
            _,mark,t,n,frame,us,late,g,applied,half,deadline,A,B=line.split(',')
            calls.append((mark,*map(int,(t,n,frame,us,late,g,applied,half,deadline)),A,B))
    assert calls and all(a[1]<b[1] for a,b in zip(calls,calls[1:]))
    start={r[2]+1:r for r in calls if r[0]=='start'}
    e=[r for r in calls if r[0]=='end']
    assert all(end[2] in start and end[3]-start[end[2]][3]==512 for end in e)
    assert all(b[2]==a[2]+1 for a,b in zip(e,e[1:]))
    full=first_full(e,(p,q))
    result=dict(model=model,profile='synthetic_max_stress',orientation=orientation,target_count=len(targets),programs=[p,q],verified_heavy=bool(full),
        gate='unmodified full wet required',fixture_hash=hash_file(fixture),tape_hash=hash_file(d/'tape.txt'),
        decoded_lanes=term,drum_tracks_hit=[11,11],break_peak=peaks[4],
        playback_peak_us=max(r[4] for r in e),firmware_late=struct.unpack('<13I',region('x0x_dbg',52))[5],
        guard_count=struct.unpack('<I',region('eng_guard_count',4))[0],dma={**dma},
        pcm_sha256=hash_file(d/'pcm.raw'), witness_sha256=hash_file(d/'dma.jsonl'))
    if arm or series=='corrected':
        runner_name,runner_digest=RUNNERS['corrected']
        assert hash_file(root/'emu/target/release'/runner_name)==runner_digest
        result.update(emulator='corrected rebuilt strict peer reference',runner_sha256=runner_digest,
            firmware_arm=arm or 'stock',elf_sha256=elf_digest,staged_fwsc_sha256=fw_digest)
    if full:
        s=start[full[2]]
        edge=[r for r in flips if r['scheduled_tick']==s[9]]; assert len(edge)==1 and edge[0]['active_half']==(s[8]^1)
        result.update(first_full=dict(frame=full[3],callback=full[2],elapsed_us=full[4],flip=edge[0]['seq'],
          full_output_bytes=edge[0]['covered_bytes'],
          missed=edge[0]['seq'] in dma['failed_edges'], end_tick=full[1],flip_tick=s[9]))
    return result

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('p',type=int)
    parser.add_argument('q',type=int)
    parser.add_argument('--model',choices=('pro','elite'),default='pro')
    parser.add_argument('--peer-reference',choices=('stock','candidate'))
    parser.add_argument('--series',choices=SERIES,default='legacy')
    args=parser.parse_args()
    print(json.dumps(measure(args.p,args.q,args.model,args.peer_reference,args.series)))
