#!/usr/bin/env python3
"""Produce aligned start/slope pairs from the exact built binary32 table."""
from pathlib import Path
import re
import struct
import sys

raw=Path(sys.argv[1]).read_text()
matches=re.findall(r'\bx0x_tanh_raw\[[^]]+\][^{;]*=\s*\{(.*?)\};',raw,re.S)
assert len(matches)==1
f32=lambda x: struct.unpack('<f',struct.pack('<f',x))[0]
values=[f32(float(x.strip().rstrip('f'))) for x in matches[0].split(',') if x.strip()]
assert len(values)==1026 and values[0]==0.0
literal=lambda x: x.hex()+'f'
slopes=[literal(f32(values[i+1]-values[i])) for i in range(257)]
starts=[literal(x) for x in values[:257]]
print('/* Exact 909 fixed-drive lerp tables, derived from x0x_tanh_raw. */')
print('#if DNBOX_D9_DIODE_TABLE == 1')
print('static const float d9_diode_slope[257] __attribute__((aligned(32))) = {')
for i in range(0,257,6): print('    '+', '.join(slopes[i:i+6])+',')
print('};\n#define D9_DIODE_START(i) x0x_tanh_raw[(i)]\n#define D9_DIODE_SLOPE(i) d9_diode_slope[(i)]')
print('#elif DNBOX_D9_DIODE_TABLE == 2\nstruct d9_lerp_pair { float start, slope; };')
print('static const struct d9_lerp_pair d9_diode_pair[257] __attribute__((aligned(32))) = {')
for i in range(257): print('    {'+starts[i]+', '+slopes[i]+'},')
print('};\n#define D9_DIODE_START(i) d9_diode_pair[(i)].start\n#define D9_DIODE_SLOPE(i) d9_diode_pair[(i)].slope\n#endif')
