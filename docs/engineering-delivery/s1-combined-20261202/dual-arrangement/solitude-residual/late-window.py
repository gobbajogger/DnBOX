#!/usr/bin/env python3
"""Read the passive stage snapshot and DMA witness around a refill edge."""
import argparse
import ast
import json
from pathlib import Path

def scan(run, words, first, last):
    symbols = [line.split() for line in words.read_text().splitlines()]
    names = [name for name, _ in symbols]
    from_addr = {int(spec.split(":")[0], 16): name for name, spec in symbols}
    edges = {}
    hz = None
    for raw in (run / "dma.jsonl").open():
        if not raw.endswith("\n"):
            continue
        row = json.loads(raw)
        if row["event"] == "dma_witness":
            hz = row["hz"]
        if row["event"] == "dma_edge":
            edges[row["seq"]] = row
    assert hz, "missing DMA witness clock"
    begin = edges[first - 1]["scheduled_tick"]
    end = edges[last]["scheduled_tick"]
    records = []
    for raw in (run / "run.log").open():
        if not raw.startswith("dnbox-stage "):
            continue
        _, tick, addr, edge, vals = raw.split(maxsplit=4)
        tick = int(tick)
        if begin <= tick <= end:
            records.append((tick, from_addr.get(int(addr, 16)), int(edge),
                dict(zip(names, ast.literal_eval(vals), strict=True))))
    assert records, "missing passive stage reports"
    for seq in range(first, last + 1):
        left = edges[seq - 1]["scheduled_tick"]
        witness = edges[seq]
        right = witness["scheduled_tick"]
        ms = lambda t: None if t is None else round((t-left) * 1e6 / hz, 3)
        events = []
        for t, signal, edge, vals in records:
            if not left <= t < right:
                continue
            if signal in ("last_us", "eng_job_arg", "eng_stage", "eng_fx_n", "eng_fx_done",
                          "eng_808_body", "eng_c1_mask", "eng_c1_next", "bass_A", "bass_B",
                          "audio_xruns", "eng_guard_count", "eng_808_diag_phase") or edge:
                arg = vals["eng_job_arg"]
                events.append(dict(us=ms(t), signal=signal, dma_marker=edge,
                    xrun=vals["audio_xruns"], last_us=vals["last_us"],
                    frames=(arg & 255) or 256, offset=(arg >> 20) & 255,
                    mix_stage=vals["eng_stage"], peer_next=vals["eng_c1_next"],
                    mask=vals["eng_c1_mask"], body=vals["eng_808_body"],
                    bass_a=vals["bass_A"], bass_b=vals["bass_B"],
                    fx_frames=vals["eng_fx_n"], fx_done=vals["eng_fx_done"],
                    probe808=vals.get("eng_808_diag_phase"),
                    lanes808={k[7:]: v for k, v in vals.items() if k.startswith("active_")},
                    prefix_low=vals.get("prefix_mask"), step_tail=vals.get("step_4")))
        yield dict(seq=seq, deadline_ms=right*1000/hz, refill_period_us=ms(right),
                   covered_bytes=witness["covered_bytes"],
                   retired_active_write=witness["retired_active_write"],
                   first_write_us=ms(witness["first_write_tick"]),
                   last_write_us=ms(witness["last_write_tick"]), events=events)

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run", type=Path)
    p.add_argument("words", type=Path)
    p.add_argument("first", type=int)
    p.add_argument("last", type=int)
    args = p.parse_args()
    for record in scan(**vars(args)):
        print(json.dumps(record))
