"""Restore the three parent files and verify the complete independent firmware tree."""
import hashlib
import json
import shutil
import sys
from pathlib import Path

archive = Path(__file__).resolve().with_name("parent")
snapshot = Path(sys.argv[1])
manifest = json.loads((archive / "firmware-sha256.json").read_text())
expected = manifest["files"]
sources = ("s1c.c", "s1u.h", "s1u_phaser.inc")
overlays = {"firmware/src/dsp/s1c/" + name for name in sources}
overlays.update({"firmware/app.ld", "firmware/src/app/fittab.h", "firmware/src/app/editor.c",
                 "firmware/src/app/main_fm1.c"})
assert len(expected) == 311 and manifest["provenance"] == "cf8e717e78b0ba71352c02f6abc04fe1ea6c5dd9"

def hashes():
    firmware = snapshot / "firmware"
    files = {}
    for p in firmware.rglob("*"):
        if p.is_symlink():
            raise ValueError(f"unexpected symlink {p}")
        if p.is_file():
            files[p.relative_to(snapshot).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return files

candidate = hashes()
if set(candidate) != set(expected):
    raise ValueError("candidate and frozen parent firmware path sets differ")
differences = {name for name, value in candidate.items() if expected[name] != value}
if differences != overlays:
    raise ValueError(f"unexpected candidate/parent firmware differences: {sorted(differences)}")
for path in sorted(overlays):
    shutil.copyfile(archive / Path(path).name, snapshot / path)
if hashes() != expected:
    raise ValueError("restored parent firmware failed path and SHA-256 verification")
print(f"Verified all {len(expected)} independent parent firmware files against {manifest['provenance']}", flush=True)
