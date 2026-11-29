"""Read real codec routing counters from the exact replay ELF and RAM."""
import json
from pathlib import Path
import struct
import subprocess
import sys

base = Path(sys.argv[1])
prefix = sys.argv[2]
result = {}
for i in range(2):
    root = base / f"{prefix}-arm-{i}-replay"
    replay = json.loads((root / "report.json").read_text())
    assert replay["duration_ms"] == 16000 and replay["strict_clock_mhz"] == 360
    row = replay["results"][0]
    assert row["load_verified"] and row["seed_intact"]
    ram = (root / "shift0" / "ram.bin").read_bytes()
    names = {}
    for line in subprocess.check_output(["nm", "-S", base / f"{prefix}-{i}/x0x.elf"],
                                         text=True).splitlines():
        words = line.split()
        if len(words) == 4:
            names[words[-1]] = int(words[0], 16) - 0x01c00000
    for name in ("cv_stage_rle_ok", "cv_stage_rle_fallback"):
        row[name], = struct.unpack_from("<I", ram, names[name])
    if i == 0:
        assert row["cv_stage_rle_ok"] == 0 == row["cv_stage_rle_fallback"]
    else:
        assert row["cv_stage_rle_ok"] + row["cv_stage_rle_fallback"] > 0
    result[f"arm{i}"] = replay
stable = ("scene_sha256","sample_rate","physical_events","synthone_pack_program",
          "live_arp_held","room_on","room_mix","delay_on","delay_mix","physical_dac_halves")
for k in stable:
    assert result["arm0"]["results"][0][k] == result["arm1"]["results"][0][k], k
for k in ("scene_sha256", "project_sha256", "sample_sha256", "fdata_sha256",
          "controller_sha256"):
    if k in result["arm0"]["inputs"]:
        assert result["arm0"]["inputs"][k] == result["arm1"]["inputs"][k], k
print(json.dumps(result, indent=2))
