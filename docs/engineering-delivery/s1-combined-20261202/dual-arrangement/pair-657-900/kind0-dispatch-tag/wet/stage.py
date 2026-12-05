"""Prepare wet companion in this scratch directory from a matching dry stage."""
from pathlib import Path
import hashlib, shutil, struct, sys, zlib
o = Path(__file__).resolve().parent
cfg, model = sys.argv[1:]
assert model in ('pro','elite')
dry = o.parent / f'{cfg}-{model}-p627-chi'
dest = o / f'{cfg}-{model}-p627-wet-chi'
data = (o / 'p627-wet-chi.objects').read_bytes()
orig = (o / 'factory.objects').read_bytes()
def parse(data):
    at = 0
    out = []
    for _ in range(7):
        n, = struct.unpack_from('<I', data, at)
        assert n <= 3840 and at + 4 + n <= len(data)
        at += 4
        out.append(data[at:at+n]); at += n
    assert at == len(data)
    return out
nor = bytearray((dry/'flash.bin').read_bytes())
base = bytes(nor)
assert len(nor) == 1048576
changed = []
for i, (old, new) in enumerate(zip(parse(orig), parse(data))):
    if old == new:
        continue
    assert old and new
    off = 0x9d000 + i*8192
    def wrapped(payload):
        h = struct.pack('<IHH5I',0x30583058,i,0,1,len(payload),
                        zlib.crc32(payload),0xffffffff,0xffffffff)
        h += struct.pack('<I',zlib.crc32(h))
        return h + b'\xff'*224 + payload
    before = wrapped(old)
    assert nor[off:off+len(before)] == before, f'dry project mismatch object {i}'
    after = wrapped(new)
    n = max(len(before),len(after))
    nor[off:off+n] = after.ljust(n,b'\xff')
    changed.append(i)
assert changed
dest.mkdir(exist_ok=False)
shutil.copyfile(dry/'run.fwsc',dest/'run.fwsc')
(dest/'flash.bin').write_bytes(nor)
sha = lambda b: hashlib.sha256(b).hexdigest()
print('objects changed:',changed)
print('unchanged package:',sha((dest/'run.fwsc').read_bytes()))
print('dry NOR:',sha(base))
print('wet NOR:',sha(nor))
print(dest)
