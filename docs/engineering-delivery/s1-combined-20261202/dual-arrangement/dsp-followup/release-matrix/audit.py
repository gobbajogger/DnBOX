#!/usr/bin/env python3
"""Fail closed on any missing/duplicate/stale/failing DnBOX case receipt."""
import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

DIRECT_WITNESS_CLOCK_HZ = 2_880_000_000  # 360 MHz, 8 witness ticks per cycle

def key(row):
    return row["case"], row["model"]

def audit(cases, pins, data):
    expected = {key(row): row for row in cases}
    if len(cases) != len(expected):
        raise ValueError("duplicate workload in manifest")
    seen = Counter(key(r) for r in data)
    rejected = []
    for k in sorted(expected.keys() - seen.keys()):
        rejected.append((*k,"missing"))
    for k in sorted(seen.keys() - expected.keys()):
        rejected.append((*k,"not in manifest"))
    for row in data:
        k = key(row)
        want = expected.get(k)
        if not want:
            continue
        problems = []
        if seen[k] != 1:
            problems.append("duplicate")
        for field in ("duration_ms","phase_ms"):
            if row.get(field) != want[field]:
                problems.append(field)
        checks = {
            "elf_sha256": pins["elf_sha256_by_model"].get(k[1]),
            "runner_sha256": pins["runner_sha256"],
            "fixture_sha256": pins["fixture_sha256_by_case"].get(k[0]),
        }
        for field, value in checks.items():
            if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value) or row.get(field) != value:
                problems.append(field)
        hz, end = row.get("witness_clock_hz"), row.get("witness_end_tick")
        if type(hz) is not int or hz != DIRECT_WITNESS_CLOCK_HZ or type(end) is not int or 1000*end < want["duration_ms"]*hz:
            problems.append("truncated witness")
        if row.get("load_verified") is not True:
            problems.append("load")
        if row.get("dma_refill_verified") is not True:
            problems.append("dma verification")
        if type(row.get("dma_scored_halves")) is not int or row["dma_scored_halves"] < want["min_dma_scored_halves"]:
            problems.append("dma coverage")
        for field in ("dma_failed_edge_count","firmware_xruns","guard_activations"):
            if type(row.get(field)) is not int or row[field] != 0:
                problems.append(field)
        if type(row.get("peak_us")) is not int or not 0 < row["peak_us"] <= 10809:
            problems.append("peak_us")
        if problems:
            rejected.append((*k, ", ".join(problems)))
    return sorted(set(rejected))

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest",type=Path)
    p.add_argument("pins",type=Path)
    p.add_argument("receipts",type=Path)
    a = p.parse_args()
    b = a.manifest.read_bytes()
    cases = json.loads(b)
    pins = json.loads(a.pins.read_text())
    if hashlib.sha256(b).hexdigest() != pins["manifest_sha256"]:
        raise SystemExit("pins refer to a different workload manifest")
    rows = [json.loads(l) for l in a.receipts.read_text().splitlines() if l]
    failed = audit(cases,pins,rows)
    print(json.dumps(dict(expected=len(cases),received=len(rows),problems=failed),indent=2))
    raise SystemExit(bool(failed))
