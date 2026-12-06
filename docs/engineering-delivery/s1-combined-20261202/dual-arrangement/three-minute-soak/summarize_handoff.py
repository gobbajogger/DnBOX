"""Summarize profiled callbacks themselves, rather than bank-lease PC counts."""
import argparse
import gzip
import json
from pathlib import Path

def summarize(report, trace):
    rows = report["mailbox_and_stage"]
    edges = {r["edge"]:r for r in rows if r["edge"]}
    dma = {r["seq"]:r for r in trace if r["event"]=="dma_edge"}
    result = []
    for edge in (report["edge"]-1, report["edge"]):
        boundary = edges[edge]
        # An in-progress edge shows the emitting callback. For a clean edge,
        # the previous finish incremented its callback ordinal once.
        ordinal = boundary["render_half"] - (not boundary["in_audio"])
        active = [r for r in rows if r["in_audio"] and r["render_half"]==ordinal]
        begin = next(r for r in active if r["store"]=="1c7c0e8")
        end = next(r for r in rows if r["store"]=="1c7c0e8" and r["render_half"]==ordinal+1
                   and not r["in_audio"] and r["tick"]>begin["tick"])
        spans = [r["packed_arg"]&255 or 256 for r in active if r["store"]=="1c3b8f0"]
        stages = [[] for _ in spans]
        cursor = -1
        for row in active:
            if row["store"]=="1c3b8f0":
                cursor += 1
            if row["store"]=="1c3b8f4":
                assert cursor>=0
                stages[cursor].append(row)
        assert sum(spans)==512 and all([x["stage"] for x in s]==[0,1,2,3,4] for s in stages)
        assert {r["worker_mask"] for r in active if r["store"]=="1c3b300"}=={10}
        fx = [r for r in active if r["store"]=="1c3b300" and r["function"]=="0200d6bc"]
        last_fx=fx[-1]
        ack=next(r for r in rows if r["store"]=="1c3b344" and r["tick"]>last_fx["tick"]
                 and r["job"]==r["done"]==last_fx["job"])
        us=lambda ticks:round(ticks/2880,3)
        deadline=dma[edge]["scheduled_tick"]
        result.append(dict(edge=edge,bytes_ready=dma[edge]["covered_bytes"],guest_callback=ordinal,
            spans_frames=spans,firmware_render_us=end["last_render_us"],observed_render_us=us(end["tick"]-begin["tick"]),
            finish_minus_deadline_us=us(end["tick"]-deadline),
            last_fx_publish_minus_deadline_us=us(last_fx["tick"]-deadline),
            last_fx_done_minus_deadline_us=us(ack["tick"]-deadline),
            stage_us={f"{i}->{i+1}":us(sum(s[i+1]["tick"]-s[i]["tick"] for s in stages))
                      for i in range(4)},worker_mask=10))
    return dict(pinned_pro=True,exact_dma_prefix_edge=report["verified_prefix_edges"],cases=result,
                scope="native emulator callback boundaries; mailbox done is not charged CPU or writer provenance")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("receipt",type=Path)
    p.add_argument("trace",type=Path)
    a=p.parse_args()
    print(json.dumps(summarize(json.loads(a.receipt.read_text()),
                       map(json.loads,gzip.open(a.trace))),indent=2))
