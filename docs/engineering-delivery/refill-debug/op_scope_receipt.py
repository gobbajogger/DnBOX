#!/usr/bin/env python3
"""Seal native op-cost attribution for a single paired PC/SP/RETS scope."""
import argparse
import hashlib
import json
from pathlib import Path

ARTIFACTS = ("dma.jsonl", "pcm.raw", "ram", "route.trace", "run.fwsc", "flash.bin")
TICKS_PER_MS = 2_880_000


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def receipt(baseline, observed, elf, lo, hi, entry, expected_calls):
    artifact_hashes = {}
    for name in ARTIFACTS:
        a, b = digest(baseline / name), digest(observed / name)
        if a != b or (observed / name).stat().st_size == 0:
            raise ValueError(f"bad replay parity for {name}")
        artifact_hashes[name] = b
    spans, entries, buckets = [], [], {}
    header_counts = None
    for line in (observed / "run.log").read_text().splitlines():
        fields = line.split()
        if not fields:
            continue
        k = fields[0]
        if k == "span-overlap":
            raise ValueError(line)
        if k == "pc" and int(fields[2]) == 1 and int(fields[3], 16) == entry:
            if lo <= int(fields[1]) < hi:
                entries.append(int(fields[1]))
        elif k == "span":
            _, c, pc, start, end, service, flash, _, _ = fields
            if int(c) != 1 or int(pc, 16) != entry:
                raise ValueError(f"unexpected timed scope: {line}")
            spans.append(tuple(map(int, (start, end, service, flash))))
        elif k == "op-scope":
            if header_counts is not None:
                raise ValueError("duplicate op header")
            header_counts = tuple(map(int, fields[1:]))
        elif k == "op-charge":
            _, pc, count, ticks = fields
            pc, count, ticks = int(pc, 16), int(count), int(ticks)
            if header_counts is None or pc in buckets or count <= 0 or ticks < count:
                raise ValueError(f"malformed op row: {line}")
            buckets[pc] = (count, ticks)
    if header_counts != (expected_calls, len(buckets)) or not buckets or len(spans) != expected_calls:
        raise ValueError("unclosed, empty or wrong number of scopes")
    if entries != [r[0] for r in spans]:
        raise ValueError("entry witness did not match returns")
    # Core-1 guest wall ticks are slice-clock samples: positive service can
    # legitimately start and finish at the same global tick.
    if any(not (lo <= a <= b <= hi and svc > xip >= 0) for a, b, svc, xip in spans):
        raise ValueError("partial or invalid scope")
    if any(a[1] > b[0] for a, b in zip(spans, spans[1:])):
        raise ValueError("overlapping scopes")
    service = sum(x[2] for x in spans)
    stalls = sum(x[3] for x in spans)
    charged = sum(t for _, t in buckets.values())
    gap = service - stalls - charged
    # Scope timing and op cost are independent emulator accounts and can differ
    # slightly (boundary charging and adjusted dispatch paths). Reject above
    # 0.2%; retain the signed residual instead of inventing a category for it.
    if abs(gap) * 500 > service - stalls:
        raise ValueError(f"opcode charge does not reconcile to core service: {gap} ticks")
    return dict(elf_sha256=digest(elf), matching_artifacts=artifact_hashes,
                tick_window=[lo,hi], scope_entry=f"{entry:08x}", calls=expected_calls,
                service_ticks=service, xip_ticks=stalls, base_op_ticks=charged,
                boundary_residual_ticks=gap, service_ms=round(service/TICKS_PER_MS, 6),
                op_charge_by_pc={f"{pc:08x}":dict(count=n,ticks=t) for pc,(n,t) in sorted(buckets.items())})


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for k in ("baseline", "observed", "elf"):
        p.add_argument(k, type=Path)
    for k in ("lo", "hi"):
        p.add_argument(k, type=int)
    p.add_argument("entry", type=lambda x: int(x, 16))
    p.add_argument("expected_calls", type=int)
    print(json.dumps(receipt(**vars(p.parse_args())), sort_keys=True, indent=2))
