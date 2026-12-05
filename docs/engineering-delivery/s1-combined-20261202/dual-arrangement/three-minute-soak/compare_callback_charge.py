"""Compare modeled instruction charge for two verified adjacent callbacks."""
import argparse
from pathlib import Path
import json

TICKS_PER_US=2880
def compare(clean, failed):
    assert clean["edge"]+1==failed["edge"] and clean["callback"]+1==failed["callback"]
    assert clean["coverage"]==4096 and 0<failed["coverage"]<4096
    assert clean["verified_prefix_edges"]>=clean["edge"]+2
    assert failed["verified_prefix_edges"]>=failed["edge"]+2
    us=lambda n:round(n/TICKS_PER_US,3)
    result={}
    for core in ("0","1"):
        a,b=[r["charged_base_ticks_by_symbol"][core] for r in (clean,failed)]
        names=a.keys()|b.keys()
        def delta(name):
            x,y=a.get(name,0),b.get(name,0)
            return dict(routine=name,clean_us=us(x),failed_us=us(y),delta_us=us(y-x))
        ranked=sorted(names,key=lambda n:abs(b.get(n,0)-a.get(n,0)),reverse=True)
        result[core]=dict(base_charge_clean_us=us(sum(a.values())),
                          base_charge_failed_us=us(sum(b.values())),
                          largest_changes=[delta(n) for n in ranked[:20]],
                          selected=[delta(n) for n in ("d9_render","d9_render_sd","d9_warm",
                            "d9_tom_add_partial","d9_tom_sweep_three","d9_emit_block",
                            "kit_sends","plat_cpu2_wait","voice_run_generic")])
    return dict(edges=[clean["edge"],failed["edge"]],callbacks=[clean["callback"],failed["callback"]],
                cores=result,scope="exclusive modeled instruction charge, not elapsed time or causal stage spans")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("clean",type=Path)
    p.add_argument("failed",type=Path)
    a=p.parse_args()
    print(json.dumps(compare(json.loads(a.clean.read_text()),json.loads(a.failed.read_text())),indent=2))
