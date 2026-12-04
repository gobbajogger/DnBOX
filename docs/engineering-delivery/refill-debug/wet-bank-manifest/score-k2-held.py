"""Same-image and same-runner evidence for the revised strict scheduling reference."""
import json,sys,struct,hashlib
from pathlib import Path
root=Path(__file__).resolve().parent
base=root/'draft/docs/engineering-delivery'
sys.path[:0]=[str(base/'native-ble-prototype/integrated-good'),
             str(base/'s1-combined-20261202/dual-arrangement/dsp-followup/release-matrix')]
from dma_score import score_dma_trace
from native_load_profiles import verify_project_seed
from bank_load import actual_wet
def sha(blob):return hashlib.sha256(blob).hexdigest()
NOTES='48;52;55;59;62;65'
def score(lane,arm):
    peer=1767-lane
    expected_fw={'stock':'f42f3fce6a5d631d5fa00cbff6d437c242f8f6a35fab132bb547882dc962eeb7',
                 'k2':'e144d9e7ca5c0219961b855368000279f38f02fad3c78cc42b08dc40666b8371'}
    expected_elf={'stock':'2f2783bfefcd60ca7f96fa760d2ca8bdd564785bfe04903f9e399c49b23ebe69',
                  'k2':'5209cf9fcffbbb05f590e53f80a06dfd308c32c410aa602d6c1b418836ac73a9'}
    project_sha={867:'880582f08656213fd65cb9140b98e8cbc9f07b1dade947449d619e1dbb336e93',
                 900:'30fe84a296a60abde2bee22c4ea946baeff9a1b15a039a025fa6400847ba0757'}
    d=root/(f'replay-stock-fused-peer-rebuilt-held-{lane}' if arm=='stock' else f'replay-k2-k2-peer-rebuilt-held-{lane}')
    assert sha((root/(f'{arm if arm=="stock" else "bank-k2"}-pro/smk37/x0x.elf')).read_bytes())==expected_elf[arm]
    assert sha((d/'run.fwsc').read_bytes())==expected_fw[arm]
    project=(root/f'fixture/held-{lane}.objects').read_bytes()
    assert sha(project)==project_sha[lane]
    verify_project_seed(project,(d/'flash.bin').read_bytes())
    assert (d/'stage.txt').read_text().split()[2:6]==['ctl','a334208b51f62bc7231ebb76a6de0dfa260033d7f7316e5b92053c540bc1d984','project',project_sha[lane]]
    log=(d/'run.log').read_text()
    assert 'flash: 0 erases / programs' in log
    assert hashlib.sha256((d/'flash.bin').read_bytes()).hexdigest()==(d/'original.sha').read_text().split()[0]
    pcm=(d/'pcm.raw').read_bytes(); assert len(pcm)%2048==0
    path=d/'dma.jsonl'
    res=score_dma_trace(path,0x01c484cc,len(pcm)//2048,include_failed_edges=True)
    events=list(map(json.loads,path.read_text().splitlines()))
    ep=[r for r in events if r['event']=='dma_epoch']; assert len(ep)==1
    edges=[r for r in events if r['event']=='dma_edge']
    finish=events[-1]['tick']
    assert 38_016_000_000<=finish<38_018_880_000
    assert res["dma_scored_halves"]==len(edges)-2 and res["dma_scored_halves"]>=1070
    assert len(edges)==(finish-ep[0]['tick'])//33423360
    assert all(r['seq']==i and r['scheduled_tick']==ep[0]['tick']+i*33423360 for i,r in enumerate(edges,1))
    assert events[-1]['next_scheduled_tick']==ep[0]['tick']+(len(edges)+1)*33423360
    lines=[]
    for l in log.splitlines():
        if l.startswith('dnbox-callback,'):
            _,kind,t,num,frame,us,late,guard,applied,half,deadline,A,B=l.split(',')
            lines.append((kind,*map(int,(t,num,frame,us,late,guard,applied,half,deadline)),A,B))
    peaks=[r[4] for r in lines if r[0]=='end']; assert len(peaks)>390
    full=[r for r in lines if r[0]=='end' and actual_wet(r[10],lane) and actual_wet(r[11],peer)]
    assert full and full[-1]==next(r for r in reversed(lines) if r[0]=='end')
    eligible=[r for r in full if not r[7]]
    ram=(d/'ram').read_bytes()
    def u32(a):return struct.unpack_from('<I',ram,a-0x01c00000)[0]
    assert u32(0x01c7c0d8)==0x44424731
    if not eligible: first=None
    else: first=dict(frame=eligible[0][3],elapsed_us=eligible[0][4])
    return dict(staged_fwsc_sha256=expected_fw[arm],elf_sha256=expected_elf[arm],
      project_sha256=project_sha[lane],tape_sha256=sha((d/'tape.txt').read_bytes()),pcm=pcm,
      dma_trace_sha256=sha(path.read_bytes()),peak_us=max(peaks),late=u32(0x01c7c0d8+20),
      first_full_even_if_guarded=dict(frame=full[0][3],elapsed_us=full[0][4],guard_applied=bool(full[0][7])),
      guard=u32(0x01c3b87c),exact_full_unguarded=first,**res)
if __name__=='__main__':
    runner_sha=sha((root/'emu/target/release/fm1-live-strict-peer-rebuilt').read_bytes())
    assert runner_sha=='673ae8f6264f9d69b9b60994ed51a9a55cb48640b722b1e0e01798d9ce079f7e'
    for lane in map(int,sys.argv[1:]):
        a,b=(score(lane,arm) for arm in ('stock','k2'))
        assert a['project_sha256']==b['project_sha256'] and a['tape_sha256']==b['tape_sha256']
        pa,pb=a.pop('pcm'),b.pop('pcm')
        for info,pcm in ((a,pa),(b,pb)):
            info['pcm_sha256']=hashlib.sha256(pcm).hexdigest()
        first_pcm_diff=next((i+1 for i in range(min(len(pa),len(pb))//2048)
            if pa[i*2048:(i+1)*2048]!=pb[i*2048:(i+1)*2048]),None)
        print(json.dumps(dict(lane=lane,runner_sha256=runner_sha,stock=a,k2=b,first_pcm_half_diff=first_pcm_diff)))
