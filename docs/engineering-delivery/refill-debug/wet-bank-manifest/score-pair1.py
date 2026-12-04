import hashlib,json,os,struct,sys
from importlib.machinery import SourceFileLoader
from pathlib import Path
phase=SourceFileLoader('phase',str(Path('score-phase.py').resolve())).load_module()
sys.path.insert(0,'src/docs/engineering-delivery/s1-combined-20261202/dual-arrangement/dsp-followup/release-matrix')
from native_load_profiles import verify_project_seed

def symbols():
    for line in Path('pro-symbols.txt').read_text().splitlines():
        p=line.split()
        if len(p)==4:
            yield p[3],(int(p[0],16)-0x1c00000,int(p[1],16))

def check(first):
    second=952-first
    projects={303:'6a40cda43ebd48f9ae9ea7c31bd13a490c66d4cf006c473c7bf5f62756645d82',
              649:'f08487292f1d2399d73569dbe1af75e41f559ae072a697ccb5649e4b08cfd682'}
    variant=os.environ.get('BANK_VARIANT','native-runs')
    assert variant in ('native-runs','native-warm','native-elite-warm')
    d=Path(f'full-bank-fixtures/{variant}/observed-{first}')
    sha=lambda data:hashlib.sha256(data).hexdigest()
    elite=variant=='native-elite-warm'
    if elite:
        package='nearest-control-src/build/lane-stock-boundary-elite/x0x-smk37-elite.fwsc'
        package_hash='3afacd56d6469ec7ae0675c55e64c522a571a7b173c153b49e8c4cd4734e9b00'
        staged_hash=Path('full-bank-fixtures/elite-stage.sha').read_text().strip()
    else:
        package='src/build/lane-stock-boundary-pro/x0x-smk37.fwsc'
        package_hash='9ef4baa18538eaf496dc64e21c7263c4fd6a2130df2b87890dc02a0e0b99e956'
        staged_hash='f42f3fce6a5d631d5fa00cbff6d437c242f8f6a35fab132bb547882dc962eeb7'
    assert sha(Path(package).read_bytes())==package_hash
    assert sha((d/'run.fwsc').read_bytes())==staged_hash
    obj=Path(f'full-bank-fixtures/pair-{first}-{second}.objects').read_bytes()
    assert sha(obj)==projects[first]
    verify_project_seed(obj,(d/'flash.bin').read_bytes())
    assert 'flash: 0 erases / programs' in (d/'run.log').read_text()
    ram=(d/'ram').read_bytes()
    sizes=dict(symbols())
    def region(name,n):
        off,count=sizes[name]; assert n==count and 0<=off<=len(ram)-n
        return ram[off:off+n]
    offsets=Path('full-bank-fixtures/native-layout.bin').read_bytes()
    part,kind,status,arp,prog,par,voices,gate,root,stage,vs,*fx=struct.unpack('<15I',offsets)
    assert part==5344 and vs==184 and prog==0xd10 and voices==0x348
    arena=region('original_bass',2*part)
    terms=[]
    for i,p in enumerate((first,second)):
        b=arena[i*part:(i+1)*part]
        assert b[kind]==2 and b[status]==1 and b[arp]==0
        assert 1+struct.unpack_from('<H',b,prog)[0]==p
        effects=[struct.unpack_from('<f',b,par+4*f)[0] for f in fx]
        roots=sorted(b[voices+j*vs+root] for j in range(6)
             if b[voices+j*vs+stage] and struct.unpack_from('<f',b,voices+j*vs+gate)[0]>0)
        terms.append(dict(program=p,effects=effects,roots=roots))
    hits=struct.unpack('<22I',region('eng_hit_ms',88))
    peaks=struct.unpack('<5H',region('eng_peak',10))
    loops,=struct.unpack('<I',region('nloops',4))
    dma,edges,rows=phase.read(d)
    assert dma['dma_scored_halves']>=666
    def wet(part,program):
        x=part.split('/')
        return (int(x[0])==program-1 and x[6]=='48;52;55;59;62;65' and
            all(any(int(y,16)&0x7fffffff for y in z.split(':')) for z in x[-2:]))
    both=[r for r in rows if r[0]=='end' and wet(r[10],first) and wet(r[11],second)]
    assert both, 'observer never saw both lanes with their full held-note wet load'
    early=[r[3] for r in both if r[7]==0]
    good=all(x['roots']==[48,52,55,59,62,65] and all(f>0 for f in x['effects']) for x in terms) and loops==5 and all(hits) and all(peaks)
    dbg=struct.unpack('<13I',region('x0x_dbg',52))
    assert dbg[0]==0x44424731 and dbg[10]==1
    guard,=struct.unpack('<I',region('eng_guard_count',4))
    early_row=next((r for r in both if r[7]==0),None)
    first_bad=next((e for e in edges if e['seq']==dma['dma_first_failed_edge']),None)
    owning=None
    if first_bad is not None:
        start=next((r for r in rows if r[0]=='start' and r[9]==first_bad['scheduled_tick'] and r[8]^1==first_bad['active_half']),None)
        end=next((r for r in rows if start and r[0]=='end' and r[2]==start[2]+1),None)
        if end and end[3]==start[3]+512:
            owning=dict(edge=first_bad['seq'],frame=end[3],callback=end[2],guard_applied=bool(end[7]),
                  deadline_tick=start[9],start_tick=start[1],end_tick=end[1],elapsed_us=end[4],covered=first_bad['covered_bytes'])
    return dict(model='elite' if elite else 'pro',profile='stress',variant=variant,programs=[first,second],project_sha=projects[first],lanes=terms,
      drums_triggered=[sum(t>0 for t in hits[i:i+11]) for i in (0,11)],peaks=peaks,break_loops=loops,
      first_wet_6_plus_6_frame=both[0][3],pre_guard_wet_6_plus_6_frames=len(early),first_full_unguarded_peak_us=early_row[4] if early_row else None,first_bad_refill=owning,load_verified=bool(good and early),
      dma_scored_halves=dma['dma_scored_halves'],dma_misses=dma['dma_failed_edge_count'],peak_us=dbg[2],xruns=dbg[5],guard=guard)

for first in (tuple(map(int,sys.argv[1:])) or (303,649)): print(json.dumps(check(first)))
