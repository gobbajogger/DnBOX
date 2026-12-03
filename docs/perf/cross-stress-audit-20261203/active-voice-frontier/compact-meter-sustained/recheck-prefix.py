import gzip,json,hashlib,sys
from pathlib import Path
short,long=map(Path,sys.argv[1:3])
def edges(run):
    with gzip.open(run/'dma.jsonl.gz','rt') as f:
        return [e for l in f if (e:=json.loads(l))['event']=='dma_edge']
a,b=edges(short),edges(long)
assert a[:650]==b[:650]
with gzip.open(short/'dac.s16le.gz','rb') as f, gzip.open(long/'dac.s16le.gz','rb') as g:
    aa,bb=(stream.read(650*2048) for stream in (f,g))
    assert aa==bb and len(aa)==650*2048
print(json.dumps({'exact_dma_prefix_edges':650,'exact_pcm_prefix_bytes':len(aa),'pcm_prefix_sha256':hashlib.sha256(aa).hexdigest()}))
