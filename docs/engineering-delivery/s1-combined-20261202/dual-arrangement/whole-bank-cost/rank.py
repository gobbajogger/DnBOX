#!/usr/bin/env python3
import csv,statistics,sys
from collections import defaultdict
scans,feature,out=sys.argv[1:-2],sys.argv[-2],sys.argv[-1]
features={int(x['program']):x for x in csv.DictReader(open(feature))}
scores={}; fields=('onset_p90_ns','steady_p95_ns','release_p90_ns')
for path in scans:
 groups=defaultdict(list)
 for row in csv.DictReader(open(path)): groups[int(row['program'])].append(row)
 assert len(groups)==906 and all(len(q)==3 for q in groups.values())
 scores[path]={p:{**{c:int(statistics.median(int(y[c]) for y in q)) for c in fields},'voices':int(q[0]['voices'])} for p,q in groups.items()}
picked={827,657,867,900,291,460,607,518}
for path,data in scores.items():
 for col in fields:
  top=sorted(data,key=lambda p:(-data[p][col], p))
  picked.update(top[:3])
 for f in ('0','1','2'):
  for b in ('0','1'):
   eligible=[p for p in data if features[p]['filter']==f and features[p]['blep']==b]
   assert eligible
   picked.add(max(eligible,key=lambda p:max(data[p][c] for c in fields)))
with open(out,'w') as f: f.write(''.join(f'{p}\n' for p in sorted(picked)))
for path,data in scores.items():
 print(path)
 for col in fields:
  print(col,*[(p,data[p][col],features[p]['name']) for p in sorted(data,key=lambda p:-data[p][col])[:6]],sep='\n')
print('shortlist',len(picked),sorted(picked))
