"""Summarize the comparable, full-voice Pro observer spans only."""
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

d = Path(sys.argv[1]) if len(sys.argv) == 2 else Path(".")
def read(f):
    return json.loads((d / f).read_text())
forward = read("paired-forward.json")
reverse = read("paired-reverse.json")
assert forward["raw_hashes_match"] and reverse["raw_hashes_match"]
for v, order in [(forward,[655,460]),(reverse,[460,655])]:
    assert v["board"]=="pro" and v["phase_ms"]==0 and v["programs"]==order
indexed = {x["logical"]:x for x in forward["rows"]}
all_pairs = read("paired-pro-summary.json")
def full(r):
    return all(sorted(v[::2])==[48,52,55,59,62,65] and all(j in (1,2,3) for j in v[1::2]) for v in r["voices"])
rows = [x for x in all_pairs if full(indexed[x["logical"]])]
assert rows
def delta(fn):
    diffs = []
    for x in rows:
        f,r=fn(x["forward"]),fn(x["reverse"])
        diffs.append((r[0]-f[1],r[1]-f[0]))
    return {"definitely_less":sum(y<0 for _,y in diffs),
            "definitely_more":sum(x>0 for x,_ in diffs),
            "median_delta_us_bounds":[round(statistics.median(x)/2880,3) for x in zip(*diffs)]}
print(json.dumps({"paired_spans":len(all_pairs),"fully_active_comparable_spans":len(rows),
                  "xrun_delta_counts":{str(k):v for k,v in Counter(tuple(x["xruns_during"]) for x in rows).items()},
                  "by_span_reverse_minus_forward":{**{k:delta(lambda o:o[k]) for k in
                 ("parallel_synth_work","simultaneous_synth","post808_to_mixB")},
                  **{f"core{i}_synth_work":delta(lambda o:o["workload_by_core"][i]) for i in (0,1)}},
                  "scope":"Actual render/ack spans matched by logical position, length and voices; no matched full-voice span crossed an XRUN. Ordered stage intervals overlap and cannot prove why the full failing callback exceeded deadline."}, indent=2))
