#!/usr/bin/env python3
"""Correlate device render publications to the next scheduled DMA edge."""
import argparse
import ast
import bisect
import json
from pathlib import Path

def trace(run: Path, words: Path):
    keys, addr = [], {}
    for name, spec in map(str.split, words.read_text().splitlines()):
        addr[int(spec.split(":")[0], 16)] = name
        keys.append(name)
    whole = [json.loads(raw) for raw in (run / "dma.jsonl").open()]
    edges = [e for e in whole if e["event"] == "dma_edge"]
    hz = next(e["hz"] for e in whole if e["event"] == "dma_witness")
    ticks = [e["scheduled_tick"] for e in edges]
    block, span = [], None
    for line in (run / "run.log").open():
        if not line.startswith("dnbox-stage "):
            continue
        _, t, a, _, values = line.split(maxsplit=4)
        t = int(t)
        field = addr.get(int(a, 16))
        ws = dict(zip(keys, ast.literal_eval(values), strict=True))
        if field == "eng_job_arg":
            arg = ws[field]
            span = {"frames": arg & 255 or 256, "begin": t,
                    "offset": (arg >> 20) & 255}
            block.append(span)
        elif span and field == "eng_c1_mask":
            span["mask"] = ws[field]
        elif span and field == "eng_stage":
            span[f"mix_{ws[field]}"] = t
        elif span and field in ("bass_A", "bass_B") and ws[field]:
            span.setdefault(field, t)
        elif span and field == "eng_fx_done" and ws[field] == ws["eng_fx_n"]:
            span["tail_done"] = t
        if field == "last_us" and block:
            if sum(s["frames"] for s in block) == 512:
                index = bisect.bisect_right(ticks, block[0]["begin"])
                if 0 < index < len(edges):
                    e = edges[index]
                    if not e["priming"]:
                        base = ticks[index - 1]
                        us = lambda x: round((x - base) * 1e6 / hz, 3)
                        timed = ("begin", "mix_0", "mix_1", "mix_2", "mix_3", "mix_4",
                                 "bass_A", "bass_B", "tail_done")
                        yield {
                            "seq": e["seq"], "deadline_ms": e["scheduled_tick"] * 1000 / hz,
                            "covered_bytes": e["covered_bytes"],
                            "retired_active_write": e["retired_active_write"],
                            "last_us": ws["last_us"], "reported_at_us": us(t),
                            "spans": [{k: us(v) if k in timed else v
                                       for k, v in s.items()} for s in block],
                        }
            block, span = [], None

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run", type=Path)
    p.add_argument("words", type=Path)
    args = p.parse_args()
    for row in trace(args.run, args.words):
        print(json.dumps(row))
