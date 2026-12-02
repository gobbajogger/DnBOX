#!/usr/bin/env python3
"""Classify one strictly replayed packed-Pro BLE base-instruction charge window."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

LO, HI = 14566983484, 14603879633
ELF_SHA = "1adb2958555d3bb0051d951a8a7831c4683bc369f01a397c5360a008cf3d4712"
FILES = ("dac.s16le", "dma.jsonl", "ram.bin", "flash.bin")


def classify(path):
    windows, rows = [], {}
    for line in path.open():
        fields = line.strip().split(",")
        if fields[0] == "dnbox-ble-window":
            windows.append(tuple(map(int, fields[1:])))
        elif fields[0] == "dnbox-ble-charge":
            job, done, entered, irq, n, cost, first, last = map(int, fields[1:])
            key = (job, done, entered, irq)
            assert key not in rows, key
            assert entered in (0,1) and irq in (0,1)
            assert LO <= first <= last < HI and 0 < n <= cost
            assert not entered or job != done
            rows[key] = (n, cost, first, last)
    assert windows == [(LO, HI, len(rows))]
    assert rows, "empty BLE charge"
    totals = Counter()
    for (job,done,entered,irq), (_,cost,_,_) in rows.items():
        phase = "idle" if job == done else "entered" if entered else "pending"
        origin = "irq" if irq else "cooperative"
        totals[f"{phase}_{origin}"] += cost
    return totals, rows


def known_cost(path):
    total = 0
    for line in path.open():
        fields = line.split(",")
        if fields[0:2] != ["dnbox-op-cost", "1"]:
            continue
        pc, cost = int(fields[2], 16), int(fields[4])
        if 0x02087000 <= pc < 0x02097000:
            total += cost
    assert total > 0
    return total


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("elf", type=Path)
    p.add_argument("baseline", type=Path, help="same unobserved native replay directory")
    p.add_argument("observed", type=Path, help="BLE-observed replay directory")
    p.add_argument("op_reference", type=Path, help="independent original op-observer run.log")
    a = p.parse_args()
    assert hashlib.sha256(a.elf.read_bytes()).hexdigest() == ELF_SHA
    parity = {}
    for file in FILES:
        first, second = [directory.joinpath(file).read_bytes()
                         for directory in (a.baseline, a.observed)]
        assert first == second, file
        parity[file] = hashlib.sha256(first).hexdigest()
    totals, rows = classify(a.observed / "run.log")
    assert sum(totals.values()) == known_cost(a.op_reference), totals
    print(json.dumps(dict(parity=parity, eighth_cycles=totals,
                          model_us={k: round(v/2880, 5) for k,v in totals.items()},
                          rows=[list(k) + list(v) for k,v in rows.items()]), indent=2))


if __name__ == "__main__":
    main()
