"""Compare all four measured 24 s held stress variants without averaging away failures."""
import argparse
import json
from pathlib import Path

def summary(p):
    combos=[(model,order,filename) for model in ("pro","elite")
            for order,filename in [([656,627],f"long-{model}-contract.json"),
                                    ([627,656],f"long-swap-{model}-contract.json")]]
    rows=[]
    for model,order,name in combos:
        r=json.loads((p/name).read_text())
        s,d,t=r["setup"],r["dma"],r["timing"]
        if (s["model"]!=model or s["programs"]!=order or s["phase_ms"]!=5 or
              s["duration_ms"]!=24000 or d["dma_scored_halves"]<1950 or
              not r["load"]["load_verified"] or r["release_certified"]):
            raise ValueError("wrong cohort or scope for "+name)
        if bool(r["held_timing_pass"]) != (t["peak_us"]<=10809 and not any(
                [d["dma_failed_edge_count"],t["firmware_xruns"],t["guard_activations"]])):
            raise ValueError("inconsistent timing pass")
        rows.append(dict(model=model,programs=order,peak_us=t["peak_us"],
                 firmware_xruns=t["firmware_xruns"],guard_activations=t["guard_activations"],
                 failed_dma=d["dma_failed_edge_count"],scored_dma=d["dma_scored_halves"],
                 pcm_sha256=d["raw_pcm_sha256"],held_timing_pass=r["held_timing_pass"]))
    return dict(scope="held-native-diagnostic",rows=rows,
                all_held_timing_pass=all(x["held_timing_pass"] for x in rows),
                release_certified=False,
                pcm_identical_between_models_by_order=[
                    rows[i]["pcm_sha256"]==rows[i+2]["pcm_sha256"] for i in range(2)])
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("receipts",type=Path)
    print(json.dumps(summary(p.parse_args().receipts),indent=2))
