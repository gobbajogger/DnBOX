#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Passive guard observation for the direct-DMA, normal-guard replay."""
import bisect
import json
import re
import struct
import subprocess
import sys
from pathlib import Path

SYMBOLS = {"eng_guard_count": (0, 4), "drum808_quiet": (0, 4),
           "guard_on": (0, 1), "guard_avg_q8": (0, 4), "x0x_dbg": (32, 4)}
NAMES = {"eng_guard_count": "activations", "drum808_quiet": "quiet",
         "guard_on": "on", "guard_avg_q8": "average_q8", "x0x_dbg": "render_us"}
LINE = re.compile(r"^store (\d+) ([01]) ([0-9a-f]+) (\d+) \d+ \d+ \d+$")
TICKS_PER_MS = 5_760_000
FULL, SHED = (int.from_bytes(struct.pack("<f", x), "little") for x in (3.2e-5, 3.2e-3))

def addresses(elf):
    out = {}
    for line in subprocess.check_output(["nm", "-S", elf], text=True).splitlines():
        f = line.split()
        if len(f) != 4 or f[-1] not in SYMBOLS:
            continue
        offset, width = SYMBOLS[f[-1]]
        if int(f[1], 16) < offset + width:
            raise ValueError(f"Unexpected symbol layout: {line}")
        out[int(f[0], 16) + offset] = NAMES[f[-1]]
    if not {"quiet", "activations", "render_us"} <= set(out.values()):
        raise ValueError("ELF does not expose direct runtime guard timing fields")
    return out

def correlate(rows, log_lines, addr, failed, expected_count):
    edges = [r for r in rows if r["event"] == "dma_edge"]
    ends = [e["scheduled_tick"] for e in edges]
    events = []
    spans = []
    on = None
    last = {}
    pending = None
    for line in log_lines:
        m = LINE.fullmatch(line.rstrip())
        if not m:
            continue
        tick, core, pc, value = (int(m[1]), int(m[2]), int(m[3], 16), int(m[4]))
        name = addr.get(pc)
        if name is None:
            continue
        if name == "render_us" and pending is not None:
            pending["trigger_render_us"] = value
            pending = None
        if name in ("quiet", "activations"):
            if core or (name == "quiet" and value not in (FULL, SHED)):
                raise ValueError(f"Unexpected guard write: {line.rstrip()}")
            if name == "activations" and value == 0:
                last[name] = value
                continue
            if name == "quiet" and value == SHED:
                if on is not None:
                    raise ValueError("Repeated guard apply without transition")
                on = tick
            if name == "quiet" and value == FULL and on is not None:
                spans.append([on, tick])
                on = None
            i = bisect.bisect_right(ends, tick)
            # The observed callback may be late; this field states which
            # bank is physically next at the write, not which callback ran.
            events.append({"kind": name, "value": value,
                           "at_ms": round(tick/TICKS_PER_MS, 6),
                           "physical_next_edge": edges[i]["seq"] if i<len(edges) else None})
            if name == "activations":
                pending = events[-1]
                pending["average_q8"] = last.get("average_q8")
        last[name] = value
    count = sum(event["kind"] == "activations" for event in events)
    if count != expected_count or (expected_count and not any(e["kind"] == "quiet" and e["value"] == SHED for e in events)):
        raise ValueError("Passive writes do not account for end-of-shot guard evidence")
    if on is not None:
        spans.append([on, rows[-1]["tick"]])
    def in_shed(tick):
        return any(lo <= tick < hi for lo,hi in spans)
    edge_ticks = {e["seq"]:e["scheduled_tick"] for e in edges}
    return {"watch_events":events,
            "shed_intervals_ms":[[round(a/TICKS_PER_MS,6),round(b/TICKS_PER_MS,6)] for a,b in spans],
            "failed_edges_during_shed":sum(in_shed(edge_ticks[i]) for i in failed),
            "failed_edges_total":len(failed),
            "first_failed_edge_ms":round(edge_ticks[min(failed)]/TICKS_PER_MS,6) if failed else None,
            "last_watch_values":last}

def main():
    mode,elf,*args=sys.argv[1:]
    addr=addresses(elf)
    if mode=="map":
        (duration,) = args
        print("ms 0",int(duration)+1)
        for a in sorted(addr):
            print(f"store {a:x}")
        return
    if mode!="correlate":
        raise ValueError("expected map or correlate")
    replay,fixture = map(Path,args)
    sys.path.insert(0,str(fixture))
    from dma_score import score_dma_trace
    trace=replay/"dma.jsonl"
    abuf=next(int(l.split()[0],16) for l in subprocess.check_output(["nm","-S",elf],text=True).splitlines() if l.endswith(" abuf"))
    pcm, remainder=divmod((replay/"stereo.s16le").stat().st_size,2048)
    if remainder:
        raise ValueError("partial PCM half")
    failed=score_dma_trace(trace,abuf,pcm_halves=pcm,include_failed_edges=True)["failed_edges"]
    rows=[json.loads(l) for l in trace.read_text().splitlines()]
    expected=json.loads((replay/"result.json").read_text())["guard_activations"]
    with (replay/"run.log").open() as stream:
        print(json.dumps(correlate(rows,stream,addr,failed,expected),indent=2))

if __name__=="__main__":
    main()
