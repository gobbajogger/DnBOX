#!/usr/bin/env python3
"""Compare the per-program median of three timing-only host passes."""
import csv,statistics,sys
from collections import defaultdict
cols=("onset_p90_ns","steady_p95_ns","release_p90_ns")
groups=[]
for p in sys.argv[1:]:
 rows=defaultdict(list)
 for r in csv.DictReader(open(p)):
  rows[int(r["program"])].append(r)
 assert set(rows)==set(range(1,907)) and all(len(v)==3 for v in rows.values())
 groups.append(rows)
o=csv.writer(sys.stdout)
o.writerow(["program","held_voices"]+[f"{p.split('/')[-1].removesuffix('.csv')}_{col}"
 for p in sys.argv[1:] for col in cols])
for p in range(1,907):
 voices={int(r["voices"]) for group in groups for r in group[p]}
 assert len(voices)==1, (p,voices)
 o.writerow([p,voices.pop()]+[int(statistics.median(int(r[c]) for r in group[p]))
  for group in groups for c in cols])
