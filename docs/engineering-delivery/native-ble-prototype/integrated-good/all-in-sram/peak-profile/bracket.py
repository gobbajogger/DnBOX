from pathlib import Path
import json,re,sys,hashlib,struct
from dma_score import score_dma_trace
root=Path(__file__).parent
order=sys.argv[1]
p=root/('stage-'+order)
ref=json.loads(next((root.parent/'all-sram').glob('docs/**/all-in-sram/sram-smoke-'+order+'.json')).read_text())
def sha(f): return hashlib.sha256(f.read_bytes()).hexdigest()
MIDI="913058 923058 913458 923458 913758 923758 913b58 923b58 913e58 923e58 914158 924158".split()
log=(p/'run.log').read_text()
assert [l.replace(' ','').lower() for l in re.findall(r'usb out: +([0-9A-Fa-f ]+)',log)]==MIDI
assert 'flash: 0 erases / programs' in log
assert sha(p/'flash.bin')==(p/'original.sha').read_text().split()[0]
hashkeys={'pcm.raw':'pcm_sha256','ram':'ram_sha256','run.fwsc':'package_sha256'}
assert all(sha(p/x)==ref[k] for x,k in hashkeys.items()), "stage replay did not exactly reproduce original PCM/RAM/package"
s={t[-1]:int(t[0],16) for l in (p/'symbols').read_text().splitlines() if len(t:=l.split())==3}
pcm=(p/'pcm.raw').stat().st_size
assert pcm%2048==0
score=score_dma_trace(p/'dma.jsonl',s['abuf'],pcm//2048,include_failed_edges=True)
failed=set(score.pop('failed_edges'))
assert all(ref[k]==score[k] for k in score), 'Independent DMA outcome changed'
h,*rows,end=map(json.loads,(p/'dma.jsonl').read_text().splitlines())
rate=h['hz']; edges={r['seq']:r for r in rows if r['event']=='dma_edge'}
assert rate==2880000000
flag=s['x0x_dbg']+16
mbox=s["fm1_c1_mb"]; master=s["eng_mastered"]; c1mask=s["eng_c1_mask"]
st=None; callbacks=[]; aligned=0; observed=[]; markers=[]
for t in log.splitlines():
    m=re.match(r'^dnbox-stage (\d+) (\w+) (\d+) (\[.*\])$',t)
    if not m: continue
    tick,addr,edge,value=m.groups();tick=int(tick);addr=int(addr,16);edge=int(edge)
    inside,i,us,hot,guard,xr,job,arg,fn,done,mastered,mask=json.loads(value)
    if st is not None and addr in (mbox,mbox+68,master,c1mask):
        markers.append(dict(tick=tick,kind={mbox:"submit",mbox+68:"done",master:"master",c1mask:"mask"}[addr],
            job=job,arg=arg,fn=hex(fn),done=done,mastered=mastered,mask=mask))
    if edge:
        assert edge in edges and tick==edges[edge]['observed_tick']
        aligned+=1
        if st is not None: observed.append(edge)
    if addr!=flag:continue
    assert inside in (0,1)
    if inside:
        assert st is None,'unclosed or recursive'
        st=(tick,i,hot,guard,xr)
        observed=[]; markers=[]
    elif st is not None:
        lo,seq,d,g,x=st
        assert seq+1==i and tick>lo and hot==d==int(ref['s1_hot_delta'],16)
        assert abs((tick-lo)*1e6/rate-us)<80
        callbacks.append(dict(lo=lo,hi=tick,callback=i,fw_us=us,hot=d,dma_edges=observed,failed_edges=[j for j in observed if j in failed],guard=[g,guard],xrun=[x,xr],stages=markers))
        st=None
assert aligned>=370 and len(callbacks)>210
picks=[c for c in callbacks if c['lo']>=4400*rate//1000]
peak=max(picks,key=lambda x:x['fw_us'])
assert peak['fw_us']==ref['peak_us'],('short peak mismatch',peak,ref['peak_us'])
print(json.dumps(dict(order=order,peak=peak,verified_callback_count=len(callbacks),aligned_edges=aligned,all_hashes={x:sha(p/x) for x in ('pcm.raw','ram','run.fwsc','dma.jsonl','flash.bin')},dma=score),indent=2))
