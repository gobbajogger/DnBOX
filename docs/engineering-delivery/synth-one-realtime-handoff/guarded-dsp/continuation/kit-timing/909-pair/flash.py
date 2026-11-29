from pathlib import Path
from sys import argv
import struct,re
fp=lambda x:struct.unpack('<f',struct.pack('<f',x))[0]
raw=Path(argv[1]).read_text().split('const float x0x_tanh_raw[1026] = {',1)[1].split('};',1)[0]
raw=[fp(float(i.strip().rstrip('fF'))) for i in raw.split(',') if i.strip()]
assert len(raw)==1026
s=Path('base.c').read_text()
a=s.index('#define D9_VCA_VT')
table='''/* Exact binary32 base and adjacent slope from x0x_tanh_raw[0..257].
 * d9_diode_pair_check verifies the generated fixed-coordinate LUT. */
typedef struct { float base, step; } d9_diode_bin;
static const d9_diode_bin d9_diode_pair[257] __attribute__((aligned(8))) = {
'''
table+='\n'.join('    {%sf, %sf},' % (raw[i].hex(), fp(raw[i+1] - raw[i]).hex()) for i in range(257))
s=s[:a]+table+'\n};\n'+s[a:]
a=s.index('    const float t0 = x0x_tanh_raw[(unsigned)i]')
b=s.index('    y.u |= sign;',a)
s=s[:a]+'''    const d9_diode_bin row = d9_diode_pair[(unsigned)i];
    const float fr = u.f - (float)i;
    fm_bits_t y = {.f = D9_ACCUMULATE(row.base, row.step, fr)};
'''+s[b:]
s+='''\n#ifdef X0X_HOST
int d9_diode_pair_check(void) {
    for (int i=0;i<257;++i) {
        const float base=x0x_tanh_raw[i];
        const float step=x0x_tanh_raw[i+1]-base;
        if (d9_diode_pair[i].base!=base||d9_diode_pair[i].step!=step) return 0;
    }
    return 1;
}
#endif
'''
Path('flash.c').write_text(s)
