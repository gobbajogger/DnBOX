"""Audit the complete 20-edge split using the paired physical and logical receipts."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path

def verify(cond,error):
    if not cond: raise ValueError(error)

def analyze(hard, staged, matched, fallback_dma, shortcut_dma):
    old=set(hard["scores"]["fallback"]["dma"]["failed_edges"]); new=set(hard["scores"]["shortcut"]["dma"]["failed_edges"])
    introduced=new-old; recovered=old-new
    verify(introduced==set(hard["new_failed"]) and recovered==set(hard["recovered"]),"physical failed-edge sets disagree")
    verify(introduced=={int(x) for x in staged},"stage capture does not cover every new physical edge")
    established={int(x) for x in matched}
    continuation=introduced-established
    verify(established<=introduced,"matched capture has a foreign edge")
    verify(continuation=={int(e) for e,m in staged.items() if m["shortcut_bytes"]==0},"primary versus stale partition disagrees")
    fallback_used=set(); state_diffs=[]; lead=[]; rows=[]
    for edge in sorted(continuation):
        verify(edge-1 in new,f"stale edge {edge} lacks a preceding real miss")
    for edge in sorted(established):
        item=matched[str(edge)]
        sw,fw=item["shortcut_witness"],item["fallback_witness"]
        s,f=item["shortcut"],item["fallback"]; other=item["fallback_target"]
        verify(item["shortcut_target"]==edge and other in fallback_dma and other not in fallback_used,f"bad unique callback join at {edge}")
        fallback_used.add(other)
        for w,raw in ((sw,shortcut_dma[edge]),(fw,fallback_dma[other])):
            verify(all(raw[k]==v for k,v in w.items()),f"matched witness differs from native DMA at {edge}")
            verify(w["geometry_ok"] and not w["trace_gap"] and not w["retired_active_write"] and 0<w["covered_bytes"]<4096,f"unusable witness at {edge}")
        verify(sw["covered_bytes"]==staged[str(edge)]["shortcut_bytes"],f"witness differs from stage receipt at {edge}")
        verify(s["logical"]==f["logical"] and s["n"]==f["n"] and s["mask"]==f["mask"],f"musical join mismatch at {edge}")
        verify(len(s["hashes"])==len(f["hashes"])==len(s["logical"]),f"missing state region at {edge}")
        for j,(sv,fv) in enumerate(zip(s["hashes"],f["hashes"],strict=True)):
            verify(len(sv)==len(fv)==7,f"wrong region count at {edge}")
            deltas=[i for i,(x,y) in enumerate(zip(sv,fv,strict=True)) if x!=y]
            if deltas:state_diffs.append({"edge":edge,"segment":j,"regions":deltas})
        faster=round(f["emit"][-1]-s["emit"][-1],3)
        verify(faster>0,f"real non-improvement on matched callback at {edge}")
        lead.append(faster)
        rows.append({"shortcut_edge":edge,"fallback_edge":other,"output_lead_us":faster})
    return {"fallback_failures":len(old),"shortcut_failures":len(new),
            "recovered":len(recovered),"new_physical":len(introduced),
            "stale_follow_ons":sorted(continuation),"matched_earlier_existing":rows,
            "earlier_emit_us_range":[min(lead),max(lead)],"unmatched_sampled_state":state_diffs}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("hard")
    p.add_argument("staged")
    p.add_argument("matched")
    p.add_argument("fallback_extended_dma")
    p.add_argument("shortcut_dma")
    p.add_argument("fallback_original_dma")
    a=p.parse_args()
    def dma(raw):
        rows=[r for line in raw.splitlines() if (r:=json.loads(line))["event"]=="dma_edge"]
        verify(len({r["seq"] for r in rows})==len(rows),"ambiguous physical edge numbers")
        return {r["seq"]:r for r in rows}
    fallback=gzip.decompress(Path(a.fallback_extended_dma).read_bytes())
    shortcut=gzip.decompress(Path(a.shortcut_dma).read_bytes())
    orig=gzip.decompress(Path(a.fallback_original_dma).read_bytes())
    vals=[Path(f).read_bytes() for f in (a.hard,a.staged,a.matched)]
    hard=json.loads(vals[0])["hard"]
    verify(hashlib.sha256(orig).hexdigest()==hard["scores"]["fallback"]["dma_sha"],"original fallback DMA pin mismatch")
    verify(hashlib.sha256(shortcut).hexdigest()==hard["scores"]["shortcut"]["dma_sha"],"original shortcut DMA pin mismatch")
    verify(fallback.splitlines()[:670]==orig.splitlines()[:670],"extended fallback epoch / first 668 edges differ")
    out=analyze(hard,json.loads(vals[1]),json.loads(vals[2]),dma(fallback),dma(shortcut))
    out["extended_fallback_prefix_edges"]=668
    vals.extend(Path(f).read_bytes() for f in (a.fallback_extended_dma,a.shortcut_dma,a.fallback_original_dma))
    out["receipt_sha256"]=[hashlib.sha256(x).hexdigest() for x in vals]
    print(json.dumps(out,indent=2))

if __name__=="__main__": main()
