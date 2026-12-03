"""Check exact admitted-sample accounting and archived A/A replay evidence."""
import gzip,hashlib,json,sys
from pathlib import Path
root=Path(sys.argv[1])
views={}
for side in ('off','on'):
 d=root/f'precert-arp-{side}'
 with gzip.open(d/'events.gz','rt') as f:
  rows=f.read().splitlines()
 views[side]={'rows':rows,
     'pcm_sha256':(d/'pcm.sha').read_text().split()[0],
     'ram_sha256':(d/'ram.sha').read_text().split()[0],
     'dma_sha256':hashlib.sha256(gzip.decompress((d/'dma.jsonl.gz').read_bytes())).hexdigest()}
 assert len((d/'witness.sha').read_text().splitlines())==5
 assert "flash: 0 erases / programs" in (d/'console.log').read_text()
assert views['off'].pop('rows')==[]
rows=views['on'].pop('rows')
assert views['off']==views['on']
assert views['on']=={'pcm_sha256':'a64d4b6b7636cede274a2dc9a6850ae8529e08068f8d480f188b438dfac58dee',
     'ram_sha256':'dd971e0068ba1ca0bd84f2c11bb45fde664aa0626ebf44d96fdae5ce9e456bf2',
     'dma_sha256':'cb1a7669bd3454969682137f4221168cfb37cc07d7da70ce98876e0c35b5961e'}
assert len(rows)==3 and rows[0]=='dnbox-endpoint-precert-window,17406892595,17445936426,a7af-pro'
keys=('core','lane','total','invalid','kbal_exact','phase_inside','admit',
      'reject_kbal','reject_tags','reject_phase','reject_step','reject_dt','reject_fractions','reject_vol1','reject_gain')
results=[]
for expected,line in enumerate(rows[1:]):
 tag,*fields=line.split(',')
 assert tag=='dnbox-endpoint-precert'
 a=dict(zip(keys,map(int,fields),strict=True))
 assert a['core']==expected==a['lane'] and a['total']==3072 and a['invalid']==0,a
 assert a['admit']+sum(v for k,v in a.items() if k.startswith('reject_'))==a['total'],a
 assert a['admit']<=min(a['kbal_exact'],a['phase_inside']),a
 results.append(a)
print(json.dumps({'window':rows[0], 'artifact_hashes':views['on'], 'counts':results},indent=2))
