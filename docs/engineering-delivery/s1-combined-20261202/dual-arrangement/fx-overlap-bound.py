"""Measure how much of a refill's FX window a perfect lookahead could hide."""
from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path
import statistics

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("symbols", type=Path)
p.add_argument("run", type=Path)
p.add_argument("--from-ms", type=float, default=4440)
p.add_argument("--to-ms", type=float, default=8350)
p.add_argument("--period-us", type=float, default=11605.333)
p.add_argument("--target-us", type=float, default=10809)
a = p.parse_args()
symbols = {int(fields[0], 16): fields[3] for line in a.symbols.read_text().splitlines()
           if len(fields := line.split()) == 4}
needed = {"eng_fx_done", "eng_fx_n", "completed_halves", "last_us", "audio_xruns"}
if not needed.issubset(symbols.values()):
    raise SystemExit(f"Missing observation symbols: {needed - set(symbols.values())}")

with (a.run / "dma.jsonl").open() as dma:
    metadata = json.loads(next(dma))
hz = metadata["hz"]
if hz <= 0:
    raise SystemExit("Invalid witness clock")

active = None
tails = {}
complete = []
with (a.run / "run.log").open() as lines:
    for line in lines:
        if not line.startswith("dnbox-stage "):
            continue
        _, raw_tick, raw_address, _, words = line.split(None, 4)
        tick, address = int(raw_tick), int(raw_address, 16)
        vals = ast.literal_eval(words)
        if len(vals) != len(symbols):
            raise SystemExit("Trace address/value mismatch")
        values = dict(zip(symbols.values(), vals))
        if symbols.get(address) == "eng_fx_done":
            done = values["eng_fx_done"]
            half = values["completed_halves"]
            n = values["eng_fx_n"]
            if done == 0:
                if n <= 0 or n > 256 or active is not None:
                    # An interrupted observation window or missing publication
                    # cannot be presented as a complete callback.
                    tails.setdefault(half, []).append(None)
                active = (half, n, tick)
            elif done >= n:
                if active is not None and done == n and active[:2] == (half, n):
                    tails.setdefault(half, []).append((n, (tick - active[2]) * 1_000_000 / hz))
                else:
                    tails.setdefault(half, []).append(None)
                active = None
        elif symbols.get(address) == "last_us":
            # render_block increments halves, then publishes this specific cost.
            finished = values["completed_halves"] - 1
            if active is not None and active[0] == finished:
                tails.setdefault(finished, []).append(None)
                active = None
            fx = tails.pop(finished, [])
            if (a.from_ms <= tick * 1000 / hz < a.to_ms and len(fx) == 2
                    and None not in fx and all(size == 256 for size, _ in fx)):
                # Full windows are deliberately generous: no admission, queue,
                # wait-after-master or sync overhead is subtracted. Only the
                # first tail has a following 256-frame block in the same half.
                complete.append((finished, values["last_us"], fx[0][1], fx[1][1],
                                 values["audio_xruns"]))
if not complete:
    raise SystemExit("No complete two-tail callbacks in this analysis window")

def stats(rows):
    if not rows:
        return None
    worst = max(rows, key=lambda x: x[1])
    residuals = [x[1] - x[2] for x in rows]
    return {
        "callbacks": len(rows),
        "first_fx_window_median_us": round(statistics.median(x[2] for x in rows), 1),
        "first_fx_window_max_us": round(max(x[2] for x in rows), 1),
        "max_remaining_if_first_fx_window_entirely_hidden_us": round(max(residuals), 1),
        "still_over_physical_period": sum(x >= a.period_us for x in residuals),
        "still_over_release_target": sum(x > a.target_us for x in residuals),
        "worst": dict(zip(("completed_half_index", "measured_cpu_us",
                           "first_window_us", "second_window_us", "cumulative_xruns_before_ack"),
                          worst)),
    }
print(json.dumps({
    "trace_clock_hz": hz,
    "all_two_tail_callbacks": stats(complete),
    "late_two_tail_callbacks": stats([x for x in complete if x[1] >= a.period_us]),
}, indent=2))
