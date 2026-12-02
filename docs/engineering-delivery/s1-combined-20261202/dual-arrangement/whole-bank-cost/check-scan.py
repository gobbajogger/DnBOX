"""Verify what actually ran in a strict dual-Synth-One held-note replay."""
import argparse
import csv
import json
import os
from pathlib import Path
import struct
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("layout", type=Path)
parser.add_argument("elf", type=Path)
parser.add_argument("ram", type=Path)
parser.add_argument("--programs", nargs=2, type=int, required=True)
parser.add_argument("--roots", nargs="+", type=int, required=True)
parser.add_argument("--arp-layout", type=Path)
parser.add_argument("--features", type=Path, required=True)
parser.add_argument("--voices", type=int, required=True)
args = parser.parse_args()
features = {int(x["program"]):x for x in csv.DictReader(open(args.features))}
(part, kind, status, arp, prog, params, voices, pool, gate, root, stage,
 voice_size, voices_count, rv_on, rv_mix, dl_on, dl_mix) = struct.unpack(
    "<17I", args.layout.read_bytes())
symbols = {}
for line in subprocess.check_output([os.environ["DNBOX_NM"], "-S", args.elf], text=True).splitlines():
    f = line.split()
    if len(f) == 4:
        symbols[f[3]] = int(f[0], 16) - 0x01c00000, int(f[1], 16)
ram = args.ram.read_bytes()

def region(sym, size):
    offset, count = symbols[sym]
    if count != size or offset < 0 or offset + count > len(ram):
        raise SystemExit(f"Wrong native layout for {sym}: {offset:#x}, {count}")
    return ram[offset:offset + count]

arena = region("original_bass", 2 * part)
rows = struct.unpack("<22I", region("eng_hit_ms", 88))
peaks = struct.unpack("<5H", region("eng_peak", 10))
loops, = struct.unpack("<I", region("nloops", 4))
lanes = []
for i in range(2):
    b = arena[i * part:(i + 1) * part]
    if b[kind] != 2:
        lanes.append(dict(kind=b[kind], status=struct.unpack_from("<b", b, status)[0]))
        continue
    held = []
    for j in range(voices_count):
        v = voices + voice_size * j
        if struct.unpack_from("<f", b, v + gate)[0] > 0 and b[v + stage]:
            held.append(struct.unpack_from("<b", b, v + root)[0])
    effects = [struct.unpack_from("<f", b, params + 4 * field)[0]
               for field in (rv_on, rv_mix, dl_on, dl_mix)]
    lanes.append(dict(kind=b[kind], status=struct.unpack_from("<b", b, status)[0],
                      arp_on=b[arp], program=1 + struct.unpack_from("<H", b, prog)[0],
                      roots=sorted(held), pool_bytes=struct.unpack_from("<i", b, pool)[0],
                      room_on=effects[0], room_mix=effects[1], delay_on=effects[2], delay_mix=effects[3]))
    if args.arp_layout:
        part_size, nheld, fired, count, count_size = struct.unpack(
            "<5I", args.arp_layout.read_bytes())
        if part_size != part:
            raise SystemExit("ARP layout does not match the voice layout")
        lanes[-1].update(arp_held=b[nheld], arp_fired=bool(b[fired]),
                         arp_active=int.from_bytes(b[count:count + count_size], "little"))
hits = [sum(t != 0 for t in rows[start:start + 11]) for start in (0, 11)]
valid = hits == [11, 11] and all(peaks) and loops == 5 and all(
    (part["kind"] == 0 and part["status"] == 1) if expected == 0 else
    (part["kind"] == 2 and part["status"] == 1 and part["arp_on"] == 0
     and part["program"] == expected
     and len(part["roots"]) == args.voices and set(part["roots"]) <= set(args.roots)
     and (part["room_on"] > 0 and part["room_mix"] > 0) == (float(features[expected]["room"]) > 0)
     and (part["delay_on"] > 0 and part["delay_mix"] > 0) == (float(features[expected]["delay"]) > 0))
    for part, expected in zip(lanes, args.programs)
)
print(json.dumps(dict(load_verified=valid, lanes=lanes, triggered_909_808=hits,
                      peak_909_808_A_B_BREAK=peaks, loops=loops), sort_keys=True))
raise SystemExit(0 if valid else 1)
