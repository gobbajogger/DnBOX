from pathlib import Path
import hashlib,json,struct,subprocess,sys
d=Path(sys.argv[1]); nm=d/'pi32v2-llvm-23.1.6-2-linux-x64/bin/llvm-nm'
sha=lambda x: hashlib.sha256(x).hexdigest()
rawresults={}
for pair in ('867-900','900-867'):
 arms=[]
 for arm in ('route-a','route-b'):
  wd=d/f'{arm}-held-{pair}'
  file=d/arm/'build'/arm/'smk37/x0x.elf'
  f=wd/'score.json'
  if not f.exists():continue
  score=json.loads(f.read_text())
  raw=(wd/'ram.bin').read_bytes()
  sy={x[-1]:(int(x[0],16),int(x[1],16)) for l in subprocess.check_output([nm,'-nS',file],text=True).splitlines() if len(x:=l.split())==4}
  sz,p,k,g,n=struct.unpack('<5I',(d/'fixtures/guest-offsets.bin').read_bytes())
  addr,sz_in_file=sy['original_bass']; assert sz_in_file==2*sz
  presets=[]
  for lane in range(2):
   off=addr-0x1c00000+lane*sz; v=memoryview(raw)[off:off+sz]
   chosen=struct.unpack_from('<H',v,p)[0]+1; presets.append(chosen)
   notes=[i for i,x in enumerate(v[k:k+128]) if x]
   assert v[g]==2 and v[n]==6 and notes==[48,52,55,59,62,65]
  assert presets==list(map(int,pair.split('-')))
  maddress, msize=sy['eng_c1_mask']; assert msize==1
  mask=raw[maddress-0x1c00000]; want=6 if arm=='route-a' else 10
  assert mask==want, (pair, arm, mask)
  console=(wd/'console.log').read_text()
  assert console.count('usb out:')==12 and 'flash: 0 erases / programs' in console
  assert (wd/'seed.bin').read_bytes()==(wd/'flash.bin').read_bytes()
  events=[json.loads(line) for line in (wd/'dma.jsonl').read_text().splitlines()]
  due=[(x['seq'],x['scheduled_tick']) for x in events if x['event']=='dma_edge']
  arms.append(dict(arm=arm,presets=presets,mask=mask,elf=sha(file.read_bytes()),ram=sha(raw),
     due_hash=sha(json.dumps(due).encode()),first_dma_tick=due[0][1],
     project=next(x for x in (wd/'recipe.txt').read_text().splitlines() if x.startswith('project ')),
     loader=next(x for x in (wd/'recipe.txt').read_text().splitlines() if x.startswith('loader ')),
     **score))
 if len(arms)!=2: continue
 a,b=arms; assert a['project']==b['project'] and a['loader']==b['loader']
 old,new=(set(x['independent']['failed_edges']) for x in arms)
 rawresults[pair]=dict(phase_equal=a['due_hash']==b['due_hash'], arm_delta_ticks=b['first_dma_tick']-a['first_dma_tick'],
                       pcm_equal=a['pcm_sha']==b['pcm_sha'], new_failed=sorted(new-old),recovered=sorted(old-new),arms=arms)
 for x in arms:
  print(pair,x['arm'],x['mask'],x['peak_us'],x['xrun'],x['guard'],x['independent']['dma_failed_edge_count'],x['independent']['dma_scored_halves'])
 print(pair,{k:len(v) if isinstance(v,list) else v for k,v in rawresults[pair].items() if k!='arms'})
(d/'route-compare.json').write_text(json.dumps(rawresults,indent=2)+'\n')
