"""Upper bound on unoccupied peer time between current mailbox generations."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path

from oracle import HZ, need, one

CASES = {400: ((1763, 1764), (1765, 1766)), 348: ((1502, 1503), (1504, 1505))}
ACK, SUBMIT = "01c00f9e", "0200a0fa"
PINS = {400: "32af5ac9a09412f2d6767038394d5d5fb5ef5358fec63ada889a944368e3ea4b",
        348: "d9147642256d5647322899a3a1ae7f08d7ef9f59153c4443f009472ddbb7bc22"}


def markers(lines, half):
    for line in lines:
        if not line.startswith("dnbox-room2,"):
            continue
        fields = line.rstrip().split(",")
        need(len(fields) == 19, "invalid ROOM2 row")
        _, t, core, lo, hi, pc, block, job, done, bad, *_ = fields
        if int(block) != half or pc not in (ACK, SUBMIT):
            continue
        t, core, lo, hi, job, done, bad = map(int, (t, core, lo, hi, job, done, bad))
        need(lo <= hi, "invalid timing interval")
        yield pc, t + lo, t + hi, core, job, done, bad


def bound(lines, half):
    rows = list(markers(lines, half))
    spans = []
    for old, new in CASES[half]:
        ack = one(rows, lambda r: r[0] == ACK and r[3] == 1 and r[4:7] == (old,old,0), "valid peer ACK")
        submit = one(rows, lambda r: r[0] == SUBMIT and r[3] == 0 and r[4:7] == (new,old,0), "valid leader submit")
        need(ack[2] <= submit[1], "overlapping ACK and submit brackets")
        spans.append(dict(ack_job=old, next_job=new, upper_ticks=submit[2] - ack[1]))
    return dict(half=half, spans=spans, upper_us=sum(s["upper_ticks"] for s in spans) / HZ)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("e484", type=Path)
    p.add_argument("older", type=Path)
    args = p.parse_args()
    result = []
    for half, path in zip((400, 348), (args.e484, args.older), strict=True):
        need(hashlib.sha256(path.read_bytes()).hexdigest() == PINS[half], "wrong archived trace")
        with gzip.open(path, "rt") as f:
            result.append(bound(f, half))
    print(json.dumps(result, indent=2))
