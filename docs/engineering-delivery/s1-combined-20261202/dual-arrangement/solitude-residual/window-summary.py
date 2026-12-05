#!/usr/bin/env python3
"""Compact pre-deadline stage intervals; not leaf-time attribution."""
import csv
import json
import sys

fields = ["model", "edge", "deadline_ms", "covered_bytes", "active_bank_write",
          "spans", "span_start_to_909_us", "909_to_808_us", "808_to_A_us",
          "A_to_B_us", "first_bank_write_us", "last_bank_write_us"]
out = csv.DictWriter(sys.stdout, fields, lineterminator="\n")
out.writeheader()
for model, path in zip(("elite", "pro"), sys.argv[1:], strict=True):
    for row in map(json.loads, open(path)):
        if row["seq"] not in (619, 621, 622):
            continue
        totals = dict.fromkeys(range(1, 5), 0.0)
        spans = []
        prev = None
        for event in row["events"]:
            if event["signal"] == "eng_job_arg":
                spans.append(event["frames"])
                prev = event["us"]
            elif event["signal"] == "eng_stage" and event["mix_stage"] and prev is not None:
                totals[event["mix_stage"]] += event["us"] - prev
                prev = event["us"]
        out.writerow(dict(model=model, edge=row["seq"], deadline_ms=round(row["deadline_ms"], 3),
            covered_bytes=row["covered_bytes"], active_bank_write=int(row["retired_active_write"]),
            spans="+".join(map(str, spans)),
            **{name: round(x, 1) if spans else None for name, x in zip(fields[6:10], totals.values(), strict=True)},
            first_bank_write_us=row["first_write_us"], last_bank_write_us=row["last_write_us"]))
