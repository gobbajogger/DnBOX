"""Two Pro diagnostic pairs. Equal totals do not hide new failed DMA edges."""
import gzip,hashlib,json,os,struct,subprocess,sys,tempfile
from pathlib import Path
from collections import Counter
c,d,thin,scorer,old_elf,layout=map(Path,sys.argv[1:])
sys.path.insert(0,str(scorer))
from dma_score import score_dma_trace
elf=c/'build/nightly-direct-pro/smk37/x0x.elf'
def table(elf):
    lines=subprocess.check_output([os.environ['DNBOX_NM'],'-nS',elf],text=True)
    return {bits[-1]:int(bits[0],16) for line in lines.splitlines() if len(bits:=line.split())==4}
def h(x):return hashlib.sha256(x).hexdigest()
def read(folder,n):
    p=folder/n
    return p.read_bytes() if p.exists() else gzip.open(str(p)+'.gz','rb').read()
def score_pair(before,after):
    ar,tr=read(before,'dac.s16le'),read(after,'dac.s16le')
    dma=[]
    stats=[]
    for p,pcm,e in [(before,ar,old_elf),(after,tr,elf)]:
        sym=table(e); buf=read(p,'ram.bin')
        da=read(p,'dma.jsonl')
        r=[json.loads(l) for l in da.splitlines()]
        dma.append(r)
        with tempfile.TemporaryDirectory(dir=c) as tmp:
            t=Path(tmp)/'dma'
            t.write_bytes(da)
            assert len(pcm)%2048==0
            ss=score_dma_trace(t,sym['abuf'],len(pcm)//2048,include_failed_edges=True)
        def w(s,i=0):return struct.unpack_from('<I',buf,sym[s]-0x1c00000+4*i)[0]
        assert w('x0x_dbg')==0x44424731
        stats.append(dict(peak_us=w('x0x_dbg',2),guard=w('eng_guard_count'),xruns=w('audio_xruns'),
                          dma_sha256=h(da),pcm_sha256=h(pcm),**ss))
    assert [s['dma_scored_halves'] for s in stats]==[669,669]
    old,new=stats
    fe1,fe2=map(set,(old.pop('failed_edges'),new.pop('failed_edges')))
    a,b=([x for x in r if x['event']=='dma_edge'] for r in dma)
    assert len(a)==len(b)==671
    assert all((x['seq'],x['active_half'],x['scheduled_tick']-a[0]['scheduled_tick'])==
               (y['seq'],y['active_half'],y['scheduled_tick']-b[0]['scheduled_tick']) for x,y in zip(a,b))
    common=[x['seq'] for x in a if not x['priming'] and x['seq'] not in fe1|fe2]
    eq=sum(ar[(i-1)*2048:i*2048]==tr[(i-1)*2048:i*2048] for i in common)
    guard=struct.unpack_from('<18I',layout.read_bytes()) if layout.stat().st_size==72 else struct.unpack_from('<17I',layout.read_bytes())
    part,kind,stat,arp,prog,params,voices,pool,gate,root,stage,vbytes,count,ron,rmix,don,dmix=guard[:17]
    sym=table(elf); buf=read(after,'ram.bin'); pos=sym['original_bass']-0x1c00000
    trace=[]
    for lane,expected in enumerate((656,627)):
        q=buf[pos+lane*part:pos+(lane+1)*part]
        vf=[voices+j*vbytes for j in range(count)]; vals=[]
        for v in vf:
            if struct.unpack_from('<f',q,v+gate)[0]==1 and q[v+stage]==1:
                vals.append(struct.unpack_from('<b',q,v+root)[0])
        program=1+struct.unpack_from('<H',q,prog)[0]
        r,d=(struct.unpack_from('<f',q,params+4*x)[0] for x in (ron,don))
        assert program==expected and sorted(vals)==[48,52,55,59,62,65]
        assert q[kind]==2 and q[stat]==1 and q[arp]==0 and r==1 and d==(1 if lane==0 else 0)
        trace.append(dict(program=program,roots=sorted(vals),room_on=r,delay_on=d))
    cand_nor=read(after,'flash.bin')
    assert cand_nor==(c/'stage/flash.bin').read_bytes()
    return dict(baseline=old,candidate=new,dl_us=new['peak_us']-old['peak_us'],
         initial_absolute_dma_tick_delta=b[0]['scheduled_tick']-a[0]['scheduled_tick'],
         unchanged_failed_edges=len(fe1&fe2),newly_failed=sorted(fe2-fe1),recovered=sorted(fe1-fe2),
         terminal_synth=trace,common_clean_halves=len(common),common_clean_pcm_identical_halves=eq,
         caveat='Ordinal/relative cadence aligned, absolute DMA arm retained separately. Clean PCM comparison excludes both runs’ identified failed edges; failed tape is not sound qualification.')

r={'dense':score_pair(d/'run',c/'dense'),'held':score_pair(thin,Path((c/'thin-path.txt').read_text().strip()))}
print(json.dumps(r,indent=2))
