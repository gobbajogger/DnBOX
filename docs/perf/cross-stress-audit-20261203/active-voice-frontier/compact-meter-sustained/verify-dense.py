"""Check dense #656/#627 long firmware evidence, keeping physical edges distinct."""
import argparse
import collections
import hashlib
import json
import math
import re
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("run", type=Path)
p.add_argument("tape", type=Path)
p.add_argument("modes", nargs="+", choices=("linear", "meter"))
a = p.parse_args()
tape = a.tape.read_text().strip()
events = [(int(t), b.lower()) for t, b in
          (event.split(":") for event in tape.split(";"))]
assert len(events) == 60 and len({note for time, note in events if time < 4600}) == 12
early = [(t, b) for t, b in events if 4700 <= t < 4750]
late = [(t, b) for t, b in events if 6600 <= t < 6650]
assert len(early) == len(late) == 24
for rows, velocity in ((early, "40"), (late, "7f")):
    assert collections.Counter(b[:2] for _, b in rows) == {"99": 12, "9a": 12}
    assert all(b[-2:] == velocity for _, b in rows)
result = {}
for mode in a.modes:
    run = a.run / mode
    score = json.loads((run / "score.json").read_text())
    state = json.loads((run / "terminal.json").read_text())
    console = (run / "run" / "console.log").read_text()
    packets = ["".join(row.split()).lower() for row in re.findall(r"usb out: +([0-9A-Fa-f ]+)", console)]
    assert packets == [b for _, b in events]
    assert score["sent_rows"] == len(events)
    assert score["input"] == hashlib.sha256(tape.encode()).hexdigest() and score["nor_unchanged"]
    assert score["dma"]["dma_scored_halves"] == 2004
    assert len(set(score["dma"]["failed_edges"])) == score["dma"]["dma_failed_edge_count"]
    assert state["triggered_909_808"] == [11, 11] and state["loops"] == 5
    assert all(state["peak_909_808_A_B_BREAK"])
    for lane, program, room_mix, delay_on, delay_mix in zip(
        state["lanes"], (656, 627), (1.0, .775), (1, 0), (.11, .755), strict=True
    ):
        assert lane["kind"] == 2 and lane["status"] == 1 and lane["program"] == program
        assert lane["roots"] == [48, 52, 55, 59, 62, 65] and lane["arp_on"] == 0
        assert lane["pool_bytes"] == 2152 and lane["room_on"] == 1
        assert math.isclose(lane["room_mix"], room_mix, abs_tol=1e-6)
        assert lane["delay_on"] == delay_on and math.isclose(lane["delay_mix"], delay_mix, abs_tol=1e-6)
    state.pop("load_verified")
    result[mode] = {"score": score, "dense_load_verified": True, "terminal": state}
if len(a.modes) == 2:
    left, right = [result[mode]["score"] for mode in a.modes]
    assert all(left[g] == right[g] for g in ("input", "project_regions", "cadence", "sent_rows"))
    ef, er = (set(data["dma"]["failed_edges"]) for data in (left, right))
    result["physical_edges"] = {"added": len(er - ef), "recovered": len(ef - er)}
result["fixture"] = {"voices_per_lane": 6, "note_tape": tape, "kit_burst_counts": [24, 24]}
print(json.dumps(result, indent=2, sort_keys=True))
