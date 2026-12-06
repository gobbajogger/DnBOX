#!/usr/bin/env python3
"""Convert observer stdout/log to the conservative pinned trace schema."""
import argparse
import ast
import sys
import hashlib
import gzip
import json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from room_credit import HZ, PIN

READY = dict(zip(("0200b8c8", "0200b8f4", "0200b932"),
                 ("0200b8cc", "0200b8f8", "0200b936")))
CONSUME = {"02020162", "0202016c", "0200d2b6", "0200d2c8"}
CAPTURE_RANGE = (12_672_000_000, 24_480_000_000)
DMA_HALF = 33_423_360
BUFFERS = ((0x01c75200, 0x01c75a00), (0x01c75a00, 0x01c76200))


def lane(addr):
    return next((i for i, (lo, hi) in enumerate(BUFFERS) if lo <= addr < hi), None)


def parse(path):
    pending = {}
    closed_half = {}
    return_to_ready = {end: ready for ready, end in READY.items()}
    with (gzip.open(path,"rt") if getattr(path,"suffix","")==".gz" else path.open()) as stream:
        for line in stream:
            if line.startswith("dnbox-stage "):
                _, tick, addr, _, snapshot = line.split(maxsplit=4)
                tick = int(tick)
                if not CAPTURE_RANGE[0] <= tick < CAPTURE_RANGE[1]:
                    continue
                state, half = ast.literal_eval(snapshot)
                if addr == "1c7c0dc" and state == 1:
                    closed_half[half] = tick
                if addr == "1c7c0e8":
                    if state == 1:
                        yield dict(pc="0200552e",core=0,half=half,tick=tick)
                    elif state == 0:
                        if half not in closed_half:
                            raise ValueError("missing actual completed-half store")
                        yield dict(pc="02005870",core=0,half=half,tick=tick,
                                   completion_store=closed_half.pop(half))
                continue
            if not line.startswith("dnbox-room2,"):
                continue
            (_, tick, core, lo, hi, pc, half, job, done, bad, poll, park,
             owner, left, right, first, count, address, caller) = line.rstrip().split(",")
            tick, core, lo, hi, half, job, done, bad, poll, park, first, count = map(
                int, (tick, core, lo, hi, half, job, done, bad, poll, park, first, count))
            owner, left, right, address = map(lambda v: int(v, 16), (owner, left, right, address))
            raw_pc = pc
            if pc == "0200bbea":
                if core in pending or caller not in return_to_ready:
                    raise ValueError("unknown Room caller or overlapping callee on a core")
                pending[core] = caller
                pc = return_to_ready[caller]
            if pc == "0200c2ee":
                if core not in pending:
                    # Capture may begin inside the first incomplete half.
                    # Do not synthesize a ready event for that half.
                    continue
                pc = pending.pop(core)
            yield dict(tick=tick, core=core, offset=[lo, hi], pc=pc, raw_pc=raw_pc, half=half,
                       job=job, done=done, bad=bad, poll=poll, park=park,
                       owner=owner, left=left, right=right, first=first, count=count,
                       address=address, caller=caller)


def compare(a, b, names):
    result = {}
    for what, name in names.items():
        def digest(p):
            with (p/name).open("rb") as f:
                return hashlib.file_digest(f, "sha256").digest()
        result[what] = digest(a) == digest(b)
    return result


def normalize(events, handoff):
    rows, active = [], None
    for e in events:
        pc = e["pc"]
        if pc == "0200552e" and e["core"] == 0:
            if active is not None:
                raise ValueError("callback start before previous callback end")
            active = [e["half"], e["tick"], []]
        elif pc == "02005870" and e["core"] == 0:
            if active is None:  # capture may start in the middle of one callback
                continue
            edge, start, events = active
            if e["half"] != edge + 1 or not start <= e["completion_store"] <= e["tick"]:
                raise ValueError("callback counter or completion store mismatch")
            rows.append((edge, start, e["tick"], events))
            active = None
        elif active is not None:
            if e["half"] not in (active[0], active[0]+1):
                raise ValueError("observation escaped callback counter")
            active[2].append(e)
    if not rows or any(b[0] != a[0] + 1 for a,b in zip(rows,rows[1:])):
        raise ValueError("missing callbacks in capture interval")
    return [row(*r, handoff) for r in rows]


def row(edge, start, end, events, handoff):
    def event(e, kind):
        return {**e, "edge": edge, "kind": kind, "observed_order": order}
    ack, idle, waits = {}, {}, {}
    windows = [[], []]  # destination 0, 1
    pending, spans = {}, {}
    lengths, tiles, reads = {}, [], [[], []]
    complete = True
    span_id = 0
    for order, e in enumerate(events):
        pc, core, job = e["pc"], e["core"], e["job"]
        if pc == "0200a240":
            part = lane(e["left"])
            if core in spans or part is None or lane(e["right"]) != part or not 1 <= e["count"] <= 256:
                complete = False
                continue
            span_id += 1
            spans[core] = [span_id, part, e["owner"], [], e["count"]]
        elif pc in READY:
            part = lane(e["left"])
            if (part is None or lane(e["right"]) != part or core in pending or not e["count"]
                    or core not in spans or spans[core][1:3] != [part,e["owner"]]):
                complete = False
                continue
            sid = spans[core][0]
            pending[core] = dict(span=sid, part=part, first=e["first"], count=e["count"],
                                 handoff_upper_ticks=handoff, ready=event(e,"ready"))
        elif pc in READY.values():
            t = pending.pop(core, None)
            if t is None or READY[t["ready"]["pc"]] != pc or core not in spans:
                complete = False
                continue
            t["end"] = event(e,"end")
            spans[core][3].append(t)
        elif pc == "0200b98c":
            sp = spans.pop(core, None)
            if core in pending:
                complete = False
            if sp is not None:
                sid, part, owner, st, frames = sp
                if not st:
                    complete = False
                else:
                    lengths[sid] = frames
                for t in st:
                    t["return"] = event(e,"return")
                    tiles.append(t)
        elif pc in CONSUME:
            part = lane(e["address"])
            if part is not None:
                reads[part].append(event(e,"consumer"))
        elif pc == "01c00f9e":
            ack[job] = event(e,"ack")
        elif pc == "01c00f52":
            idle[job] = event(e,"idle")
        elif pc == "0200a0fa":
            prev = (job - 1) & 0xFFFFFFFF
            if prev in ack and prev in idle:
                windows[1].append(dict(ack=ack[prev], idle=idle[prev], submit=event(e,"submit")))
        elif pc == "0200a07c":
            waits[job] = event(e,"wait_start")
        elif pc == "0200a0c6" and job in waits and job in ack:
            windows[0].append(dict(ack=ack[job], wait_start=waits.pop(job),
                                   wait_success=event(e,"wait_success")))
    # Pick the core/lane with latest original source publication. If uncertain,
    # neither can safely be called critical. Work between start/end is observed,
    # not assumed idle. Show missing markers on the highest-ranking rows.
    def limits(e):
        return [e["tick"] + off for off in e["offset"]]
    valid = []
    for t in tiles:
        ret=t["return"]
        # Same-core instruction execution order is exact even when two
        # observed instructions share a global timestamp/slice bracket.
        # Cross-core reads still need absolute ordering independent of log order.
        c = [e for e in reads[t["part"]] if
             (e["core"] == ret["core"] and e["observed_order"] > ret["observed_order"]) or
             (e["core"] != ret["core"] and limits(e)[0] >= limits(ret)[1])]
        if not c:
            complete = False
            continue
        consumer = min(c,key=lambda e:e["observed_order"])
        if consumer["core"] == ret["core"]:
            # Proven causal order can tighten read's lower bound, but never
            # invent a timestamp within a shared core-1 slice.
            consumer={**consumer,"offset":[max(consumer["offset"][0],limits(ret)[0]-consumer["tick"]),
                                           consumer["offset"][1]]}
        t["consumer"] = consumer
        valid.append(t)
    if pending or spans or not valid:
        complete = False
    candidates = {}
    for t in valid:
        key = (t["part"],t["ready"]["core"])
        candidates.setdefault(key, []).append(t)
    last = sorted(candidates.values(), key=lambda a: max(limits(t["return"])[0] for t in a), reverse=True)
    picked = last[0] if last else []
    if len(last)>1:
        # Overlapping terminal timing can swap which lane is critical.
        if max(limits(t["return"])[0] for t in picked) < max(
                limits(t["return"])[1] for t in last[1]):
            complete = False
    core = picked[0]["ready"]["core"] if picked else 0
    return dict(edge=edge, start=start, end=end, critical_core=core, markers_complete=complete,
                tiles=picked, peer_windows=windows[1-core], span_lengths={
                    str(t["span"]): lengths[t["span"]] for t in picked})


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("capture",type=Path); p.add_argument("reference",type=Path)
    p.add_argument("elf",type=Path); p.add_argument("--handoff-upper-ticks",required=True,type=int)
    a=p.parse_args()
    if a.handoff_upper_ticks<=0:
        p.error("a positive independently established handoff bound is required")
    with a.elf.open("rb") as f:
        pin=hashlib.file_digest(f,"sha256").hexdigest()
    if pin!=PIN:
        p.error("wrong pinned Pro ELF")
    parity=compare(a.capture,a.reference,{"dma":"dma.jsonl","pcm":"dac.s16le",
                                           "nor":"flash.bin","ram":"ram.bin"})
    if not all(parity.values()):
        p.error(f"observer changed strict output: {parity}")
    archive=a.capture/"run.log.gz"
    callbacks = normalize(parse(archive if archive.exists() else a.capture/"run.log"),a.handoff_upper_ticks)
    lo, hi = CAPTURE_RANGE
    if callbacks[0]["start"] > lo + 3*DMA_HALF or callbacks[-1]["end"] < hi - 3*DMA_HALF:
        p.error("capture did not cover the pinned heavy interval")
    # Bind observer occupancy to the same complete, gap-free DMA witness
    # stream validated against the existing exact baseline.
    with (a.reference/"dma.jsonl").open() as f:
        edges = [ev for line in f if (ev := json.loads(line)).get("event") == "dma_edge"]
    if not edges or any(ev["seq"] != i or ev.get("trace_gap") or not ev.get("geometry_ok")
                        for i, ev in enumerate(edges,1)):
        p.error("reference does not contain the exact contiguous DMA witness")
    if edges[0]["observed_tick"] > lo or edges[-1]["observed_tick"] < hi - DMA_HALF:
        p.error("DMA witness does not cover pinned interval")
    out=dict(elf_sha256=pin,hz=HZ,parity=parity,callback_inventory_complete=True,
             callbacks=callbacks)
    json.dump(out, __import__("sys").stdout, separators=(",",":"))

if __name__=="__main__":
    main()
