"""Check the active one-minute replay interval after the strict SRAM gate."""
import hashlib
import json
import re
import sys
from pathlib import Path

from score_sram_baseline import score
from strict_sram_gate import RAM_BASE, addresses

ACTIVE = (9200, 24200, 39200, 54200)
END = 69200
EXPECT = {"657-900": bytes.fromhex("337f4d00"), "900-657": bytes.fromhex("4d00337f")}

def need(condition, error):
    if not condition:
        raise ValueError(error)

def receipt(run, order):
    base = score(run)
    log = (run / "run.log").read_text()
    need("usb: Configured" in log and "flash: 0 erases / programs" in log, "missing USB or zero-write witness")
    tape = (run / "midi.tape").read_text()
    want = [(int(t), b.lower()) for t, b in (item.split(":") for item in tape.strip().split(";"))]
    got = [(int(t), b.replace(" ", "").lower()) for t, b in
           re.findall(r"\[ *(\d+) ms\] usb out: +([0-9A-Fa-f ]+)", log)]
    need(len(want) == 256 and [b for _, b in got] == [b for _, b in want], "byte or event delivery mismatch")
    delta = [seen - scheduled for (seen,_), (scheduled,_) in zip(got, want)]
    need(all(0 <= dt <= 100 for dt in delta), "event delivery out of recorded time window")
    ram = (run / "ram").read_bytes()
    sy = addresses(run / "symbols")
    ctrl = sy["perf_ctl"] - RAM_BASE
    need(ram[ctrl:ctrl+4] == EXPECT[order], f"wrong lane order: {ram[ctrl:ctrl+4].hex()}")
    need(ram[sy["fm1_c1_on"] - RAM_BASE] == 1, "audio worker disabled")
    head, *rows, foot = map(json.loads, (run / "dma.jsonl").read_text().splitlines())
    hz = head["hz"]
    need(foot["tick"] >= END * hz // 1000, "capture ended before full active interval")
    failed = set(base["dma"]["failed_edges"])
    bins = []
    for ms in ACTIVE:
        seq = [x["seq"] for x in rows if x["event"] == "dma_edge" and
               ms * hz // 1000 <= x["scheduled_tick"] < (ms + 15000) * hz // 1000]
        need(len(seq) in (1292, 1293), f"missing 15-second DMA coverage at {ms}")
        bins.append(dict(from_ms=ms, refills=len(seq), failed=sum(i in failed for i in seq)))
    need(sum(b["refills"] for b in bins) in (5170, 5171), "incomplete 60-second sample")
    return dict(order=order, confirmed_midi_events=len(got), max_delivery_lag_ms=max(delta),
                active=bins, tape_sha256=hashlib.sha256(tape.encode()).hexdigest(), **base)

if __name__ == "__main__":
    print(json.dumps(receipt(Path(sys.argv[1]), sys.argv[2]), indent=2))
