"""Read the early BREAK call-site counters from an admitted diagnostic replay."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess

FIELDS = (
    "eng_site_eligible_frames",
    "eng_site_kit_frames",
    "eng_site_chicago_frames",
    "eng_site_break_frames",
)
RAM_BASE = 0x1C00000


def read_counts(elf, replay, shift):
    report = json.loads((replay / "report.json").read_text())
    if hashlib.sha256(elf.read_bytes()).hexdigest() != report["inputs"]["elf_sha256"]:
        raise ValueError("ELF digest does not match replay")
    rows = [r for r in report["results"] if r["offset_ms"] == shift]
    if len(rows) != 1 or rows[0]["load_verified"] is not True:
        raise ValueError("replay did not verify the requested workload")
    if report["strict_clock_mhz"] != 360 or not report["diagnostic_full_tail"]:
        raise ValueError("unexpected diagnostic clock or tail mode")
    ram = (replay / f"shift{shift}" / "ram.bin").read_bytes()
    symbols = subprocess.check_output(["nm", "-S", str(elf)], text=True)
    locations = {}
    for line in symbols.splitlines():
        words = line.split()
        if len(words) == 4 and words[-1] in FIELDS:
            locations[words[-1]] = (int(words[0], 16) - RAM_BASE, int(words[1], 16))
    counts = {}
    for name in FIELDS:
        loc, size = locations.get(name, (-1, 0))
        if size != 4 or loc < 0 or loc + size > len(ram):
            raise ValueError(f"missing or invalid {name}")
        counts[name], = struct.unpack_from("<I", ram, loc)
    eligible, kit, chicago, decoded = counts.values()
    if not (0 <= decoded <= chicago <= kit <= eligible):
        raise ValueError("impossible route admission counters")
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("elf", type=Path)
    parser.add_argument("replay", type=Path)
    parser.add_argument("--shift", type=int, default=0)
    args = parser.parse_args()
    try:
        counts = read_counts(args.elf, args.replay, args.shift)
    except (ValueError, OSError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        parser.error(str(exc))
    print(json.dumps(counts, indent=2))


if __name__ == "__main__":
    main()
