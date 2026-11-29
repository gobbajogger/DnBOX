"""Check the exact arpeggiated callback which switched the Chicago scheduling mode."""
from pathlib import Path
from hashlib import sha256
import json
import struct

root = Path(__file__).resolve().parent / "proof"
TARGET = 450 << 9

def observed(arm):
    path = root / arm
    labels = {int(fields[1], 16): fields[2] for line in (path/"timing.map").read_text().splitlines()
              if len(fields := line.split()) == 3 and fields[0] == "store"}
    abuf = min(address for address, label in labels.items() if label == "pcm")
    active = None
    bank = None
    rows = {}
    current_frame = None
    with (path/"run/shift0/run.log").open() as log:
        for line in log:
            if not line.startswith("store "):
                continue
            _, tick, _, address, value, *_ = line.split()
            address, tick, value = int(address, 16), int(tick), int(value)
            label = labels[address]
            if label == "frame":
                current_frame = value
            if label == "audio" and value == 1:
                active = {"tick": tick, "frame": current_frame, "chicago": 0, "rollback": 0}
                bank = {}
            elif active is not None and label == "pcm":
                bank[address] = value
            elif active is not None and label in {"chicago", "rollback"}:
                active[label] += 1
            elif active is not None and label == "last_us":
                active[label] = value
            elif active is not None and label == "audio" and value == 0:
                if len(bank) != 1024:
                    raise ValueError(f"{arm} time {active['tick']} rendered {len(bank)} words")
                order = sorted(bank)
                assert order in [list(range(abuf, abuf + 4096, 4)), list(range(abuf + 4096, abuf + 8192, 4))]
                active["pcm"] = sha256(struct.pack("<1024I", *(bank[address] for address in order))).hexdigest()
                if active["frame"] is not None:
                    rows[active["frame"]] = active
                active = None
    return rows

shots = {arm: observed(arm) for arm in ("candidate", "control", "rollback")}
target = {arm: run[TARGET] for arm,run in shots.items()}
assert len({row["tick"] for row in target.values()}) == 1
assert len({row["pcm"] for row in target.values()}) == 1
assert target["candidate"]["chicago"] > 0
assert target["control"]["chicago"] == 0
assert target["rollback"]["rollback"] > 0
prefix = set.intersection(*(set(run) for run in shots.values()))
prefix = [frame for frame in prefix if frame < TARGET]
assert len(prefix) >= 50
assert all(len({(run[frame]["pcm"], run[frame]["tick"]) for run in shots.values()}) == 1 for frame in prefix)
print(json.dumps({"equal_prefix_halves":len(prefix),"cases":target},indent=2))
