"""Aggregate two disjoint same-image measurements; no totals across cores."""
import argparse
import collections
import json
from pathlib import Path

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('prefix',type=Path)
p.add_argument('tail',type=Path)
a=p.parse_args()
docs=[json.loads(x.read_text()) for x in (a.prefix,a.tail)]
result=[]
for core in (0,1):
    merged=collections.defaultdict(lambda:[0,0])
    total=[]
    for item in docs:
        m=item["mappings"][core]
        assert m["core"]==core
        sums=[0,0]
        for name,b,s,delta in m["base_charge_changes_ticks"]:
            assert delta==s-b
            merged[name][0]+=b
            merged[name][1]+=s
            sums[0]+=b
            sums[1]+=s
        assert sums==[m["base"],m["stock"]]
        total.append(sums)
    result.append({
        "core":core,
        "prefix_base_us":[v/2880 for v in total[0]],
        "tail_base_us":[v/2880 for v in total[1]],
        "total_base_us":[sum(r[i] for r in total)/2880 for i in (0,1)],
        "cache_misses":[[doc["windows"][side]["observed_xip_misses"][core] for doc in docs]
                         for side in ("baseline","stock6k")],
        "by_function_us":[[name,b/2880,s/2880,(s-b)/2880]
                          for name,(b,s) in sorted(merged.items(),key=lambda p:(-abs(p[1][1]-p[1][0]),p[0]))],
    })
print(json.dumps(result,indent=2))
