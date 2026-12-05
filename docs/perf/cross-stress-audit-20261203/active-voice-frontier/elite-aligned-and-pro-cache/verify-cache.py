"""Check exact replay, bounded cache observer counts and modeled charge scope."""
import argparse,collections,gzip,hashlib,json
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('canonical',type=Path);p.add_argument('observed',type=Path)
a=p.parse_args(); q=a.observed
score=json.loads((a.canonical/'score.json').read_bytes())
assert (a.canonical/'score.json').read_bytes()==(q/'score.json').read_bytes()
assert score['nor_unchanged'] and score['elf']=='adc326983bf3c19ff9c67fe61bbdbcd45e25128bd67db35ab18c7b1ff348101e'
s=json.loads((q/'run'/'pcm-comparison.json').read_bytes())
assert s['equal'] and s['pcm_sha256']==s['reference_pcm_sha256']==score['pcm'] and s['pcm_bytes']==s['reference_bytes']
digests={Path(n).name:d for l in (q/'exact-provenance.sha').read_text().splitlines() for d,n in [l.split(maxsplit=1)]}
assert digests['flash.bin']==score['nor_sha']
hash=lambda b: hashlib.sha256(b).hexdigest()
for f,k in (('ram.bin.gz','ram_sha'),('dma.jsonl.gz','dma_sha')):
    x=gzip.decompress((a.canonical/'run'/f).read_bytes())
    y=gzip.decompress((q/'run'/f).read_bytes())
    assert x==y and hash(y)==score[k]
log=(q/'run'/'run.log').read_bytes();assert hash(log)==digests['run.log']
rows={}; raw=collections.Counter(); scoped=None; simple=None
for line in log.decode().splitlines():
    p=line.split(',')
    name=p[0]
    if name=='dnbox-late-cache-window':
        assert scoped is None;scoped=list(map(int,p[1:]))
    elif name=='dnbox-cache-window':
        assert simple is None;simple=list(map(int,p[1:]))
    elif name=='dnbox-late-cache':
        core,scope,source,half,n=map(int,p[1:]); key=(core,scope,source,half)
        assert core in (0,1) and scope in (0,1,2) and source in (0,1,2) and n>0 and key not in rows
        rows[key]=n
    elif name=='dnbox-cache-miss':
        core=int(p[1]); addr=int(p[2],16);n=int(p[3]); assert core in (0,1) and addr%64==0 and n>0
        raw[core]+=n
lo,hi=38776637774,38876907854
totals=[sum(v for (c,*_),v in rows.items() if c==i) for i in (0,1)]
assert scoped==[lo,hi,len(rows),8648,575,0] and simple[:2]==[lo,hi]
assert totals==[raw[0],raw[1]]==[8648,575]
by=collections.Counter()
for (c,s,src,h),n in rows.items():
    by[(c,('outside-render','inside-render','unknown')[s],'data' if src==0 else 'code fetch')]+=n
out={'score':score,'pcm_comparison':json.loads((q/'run'/'pcm-comparison.json').read_text()),
     'window':[lo,hi],'counts_by_scope':[dict(core=c,scope=s,type=src,count=n,base_model_us=round(n*2400/2880,6))
          for (c,s,src),n in sorted(by.items())],
     'raw_buckets':[list(k)+[n] for k,n in sorted(rows.items())],
     'canonical_provenance':digests}
print(json.dumps(out,sort_keys=True,indent=2))
