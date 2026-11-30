#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Copy an emulator stage and seed all five default BREAKs beside the split bank."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

p = argparse.ArgumentParser(description=__doc__)
for arg in ('source', 'stage', 'output', 'pack'):
    p.add_argument(arg, type=Path)
a = p.parse_args()
s = bytearray((a.stage / 'seed.bin').read_bytes())
pack = a.pack.read_bytes()
if hashlib.sha256(pack).hexdigest() != 'd5e003e878ab46d6051d6cff16be557fbdfde7fccaa9255e4217bb5ffb51fa43':
    p.error('unexpected 906-program pack identity')
if len(s) != 0x100000:
    p.error('not a 1 MiB emulator seed')

def bank():
    return bytes(s[0xe3000:0xf4000] + s[0xd2000:0xd2000 + len(pack) - 0x11000])

if bank() != pack:
    p.error('stage does not already contain the verified split bank')
root = a.source / 'assets/default-breaks'
manifest = json.loads((root / 'default-breaks.json').read_bytes())
imgs = a.output.with_name(a.output.name + '-sample-inputs')
import subprocess
import sys
subprocess.run([sys.executable, str(a.source / 'tools/default_breaks.py'), str(imgs)], check=True)
for slot, lo, hi in ((1, 0xc2000, 0xd2000), (2, 0xd6000, 0xe3000)):
    b = (imgs / f'slot{slot}.img').read_bytes()
    expected = 512 + sum(x['adpcm_bytes'] for x in manifest['assets'] if x['slot'] == slot)
    if expected != len(b) or len(b) > hi-lo:
        p.error(f'slot {slot} active bytes do not fit')
    s[lo:hi] = b.ljust(hi - lo, b'\xff')
assert bank() == pack
shutil.copytree(a.stage, a.output)
(a.output / 'seed.bin').write_bytes(s)
meta = json.loads((a.output / 'inputs.json').read_bytes())
meta['seed_sha256'] = hashlib.sha256(s).hexdigest()
(a.output / 'inputs.json').write_text(json.dumps(meta, indent=2))
