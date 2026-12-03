from pathlib import Path
import ast,json,sys
path=Path(sys.argv[1])
lines=(path/'dma.jsonl').read_text().splitlines()
h,*records,end=map(json.loads,lines)
epochs=[r for r in records if r['event']=='dma_epoch']
assert len(epochs)==1
arm=epochs[0]['tick']; period=33_423_360
edges=[r for r in records if r['event']=='dma_edge']
assert all(r['seq']==i and r['scheduled_tick']==arm+i*period for i,r in enumerate(edges,1))
assert end['next_scheduled_tick']==arm+(len(edges)+1)*period
assert len((path/'dac.s16le').read_bytes())==len(edges)*2048
print(f'exact cadence: anchor={arm}, period={period}, n={len(edges)}, footer={end["next_scheduled_tick"]}')
rows=[]
for l in (path/'run.log').read_text().splitlines():
 if l.startswith('dnbox-stage '):
  _,t,addr,edge,vals=l.split(' ',4)
  rows.append((int(t),int(addr,16),int(edge),ast.literal_eval(vals)))
if rows:
 win_lo=12_816_000_000; win_hi=17_856_000_000
 # Keep only measurements whose entire previous-refill interval is in window.
 use=[x for x in rows if x[1]==0x1c7c0f8 and win_lo+period<=x[0]<win_hi]
 print('window refill counters',len(use),'peak_us',max(x[3][0] for x in use),
       'over_10809',sum(x[3][0]>10809 for x in use))
 print('guard/xrun start',next(x for x in reversed(rows) if x[0]<win_lo),
       'window end',next(x for x in reversed(rows) if x[0]<win_hi))
 for a in [0x1c3b87c,0x1c3b600,0x1c3b6f8]:
  v=[x for x in rows if x[1]==a]
  print(hex(a),[(x[0],x[3]) for x in v if win_lo<=x[0]<win_hi][:12])
