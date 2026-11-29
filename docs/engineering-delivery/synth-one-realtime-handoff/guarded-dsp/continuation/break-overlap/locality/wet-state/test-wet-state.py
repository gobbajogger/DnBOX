"""Negative controls for a real admitted RAM dump, without re-running a shot."""
import importlib.util
from pathlib import Path
import struct
import sys
import json

here=Path(__file__).parent
spec=importlib.util.spec_from_file_location('wet',here/'wet-state.py')
wet=importlib.util.module_from_spec(spec)
spec.loader.exec_module(wet)

layout,elf,root=map(Path,sys.argv[1:])
a=dict(zip(wet.FIELDS,struct.unpack('<'+'I'*len(wet.FIELDS),layout.read_bytes())))
syms=wet.symbols(elf)
addr,count=syms['original_bass']
assert count==a['part_size']*2
report=json.loads((root/'report.json').read_text())
assert report['inputs']['s1_owner']=='a'
assert report['inputs']['elf_sha256']==wet.digest(elf.read_bytes())
sm=wet.smapping(elf,elf.read_bytes(),syms)
dump=(root/'shift0'/'ram.bin').read_bytes()
wet.score(a,dump,addr,sm)

def reject(msg,field,val,fmt='i',add=0,raw=None):
    d=bytearray(dump)
    offset=addr-wet.RAM+a[field]+add if raw is None else raw-wet.RAM
    struct.pack_into('<'+fmt,d,offset,val)
    try:
        wet.score(a,d,addr,sm)
    except ValueError as e:
        assert msg in str(e),(msg,str(e))
    else:
        raise AssertionError('negative control passed: '+msg)

reject('invalid decimator','dec',-1)
# Keep positive target controls and allocation; arrange a live tap longer
# than the stored history can cover while the knob target still looks right.
reject('exceeds dly_fits','cur',10.0,'f',4*sm[a['dlt']])
reject('delay banks','pool',1,'I')
reject('no active Room output','r1',0,'Q')
print('PASS: valid real shot accepted; bypass, short history, broken bank, and dry Room all rejected')
