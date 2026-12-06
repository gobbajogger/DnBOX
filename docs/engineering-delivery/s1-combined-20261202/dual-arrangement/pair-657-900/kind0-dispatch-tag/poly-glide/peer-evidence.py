#!/usr/bin/env python3
"""Matched #627 instrumentation: only count tiles handed over to split_upper."""
import argparse
import ast
import json
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("words", type=Path)
p.add_argument("trace", type=Path)
p.add_argument("library_windows", type=Path)
p.add_argument("native_split_upper", type=lambda a: int(a, 0))
a = p.parse_args()
pairs = [x.split() for x in a.words.read_text().splitlines()]
keys = [k for k, _ in pairs]
addr = {int(x.split(":")[0], 16): k for k, x in pairs}
windows = {int(half) - 1: (int(lo), int(hi), int(us))
           for half, lo, hi, us in (row.split() for row in a.library_windows.read_text().splitlines())}
results = {k: [] for k in windows}
armed = {}
with a.trace.open() as f:
    for l in f:
        if not l.startswith("dnbox-stage "):
            continue
        _, ts, at, edge, payload = l.split(maxsplit=4)
        t = int(ts)
        if not any(lo <= t <= hi for lo, hi, _ in windows.values()):
            continue
        w = dict(zip(keys, ast.literal_eval(payload), strict=True))
        h = w["halves"]
        if h not in windows or not windows[h][0] <= t <= windows[h][1]:
            continue
        x = addr.get(int(at, 16))
        if x == "eng_job_arg":
            s = {"frames": (w[x] & 255) or 256, "jobs": []}
            results[h].append(s)
        elif not results[h]:
            continue
        else:
            s = results[h][-1]
            if x == "eng_stage" and w[x] == 2:
                s["stage2"] = t
            if x == "peer_phase" and w[x] == 2:
                s["published"] = t
            if x == "eng_c1_next" and w[x] == 5:
                s["kit_retire"] = t
            if x == "mb_job" and w["mb_fn"] == a.native_split_upper:
                n = w["work_len"]
                assert w["work_addr"] and 0 < n <= s["frames"]
                rec = {"frames": n, "first_job_tick": t, "job_id": w[x]}
                s["jobs"].append(rec)
                assert w[x] not in armed
                armed[w[x]] = rec
            if x == "work_ready" and w["mb_job"] in armed:
                rec = armed[w["mb_job"]]
                if w[x] == rec["frames"] and w["mb_done"] != w["mb_job"]:
                    rec["all_ready"] = t
            if x == "mb_done" and w[x] in armed:
                armed.pop(w[x])["ack"] = t
assert not armed
assert all("ack" in x and "all_ready" in x for st in results.values() for s in st for x in s["jobs"])
assert [[s["frames"] for s in v] for v in results.values()] == [[256,256],[12,244,256]]
print(json.dumps(results, indent=2))
