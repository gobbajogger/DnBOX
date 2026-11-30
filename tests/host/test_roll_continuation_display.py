"""Render a 303 note crossing a page and a pattern loop, then check edge cues."""

import pathlib
import subprocess
import sys

from PIL import Image


root = pathlib.Path(__file__).resolve().parents[2]
binary = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else root / "build/host/x0x_host")
out = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else root / "build/roll-continuation")
out.mkdir(parents=True, exist_ok=True)
subprocess.run([str(binary), str(root / "tests/scenarios/roll_continuation.x0x"), str(out)], check=True)


def green(image, x, y):
    rgb = image.getpixel((x, y))
    return rgb[1] > rgb[0] + 30 and rgb[1] > rgb[2] + 30


def note_center_y(image, x):
    rows = [y for y in range(20, 143) if green(image, x, y)]
    assert rows, f"missing note at x={x}"
    return rows[len(rows) // 2]


for stem in ("page", "loop"):
    before = Image.open(out / f"roll_{stem}_out.png").convert("RGB")
    outgoing = Image.open(out / f"roll_{stem}_out_connected.png").convert("RGB")
    incoming = Image.open(out / f"roll_{stem}_in.png").convert("RGB")
    assert not green(before, 236, note_center_y(before, 233)), f"{stem}: premature right cue"
    assert green(outgoing, 236, note_center_y(outgoing, 233)), f"{stem}: disconnected right cue"
    assert green(incoming, 30, note_center_y(incoming, 41)), f"{stem}: missing left cue"

short = out / "short"
short.mkdir(exist_ok=True)
subprocess.run([str(binary), str(root / "tests/scenarios/roll_short_tie.x0x"), str(short)], check=True)
short_image = Image.open(short / "fractional_tie.png").convert("RGB")
tie_y = note_center_y(short_image, 53)
assert green(short_image, 60, tie_y), "short tied endpoint has no brick"
assert not green(short_image, 63, tie_y), "connector overdraws short tied endpoint"

print("roll continuation display: page and loop cues PASS")
