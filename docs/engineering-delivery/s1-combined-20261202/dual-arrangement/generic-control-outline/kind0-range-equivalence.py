"""Build a bitwise host comparison of the two exact kind-0 helper bodies."""
import re
from pathlib import Path
import subprocess
import sys
import tempfile

before, after = [Path(p).read_text() for p in sys.argv[1:]]
def leaf(source, name):
    start = re.search(r"static inline .* float " + name + r"\(", source)
    assert start, name
    return source[start.start():source.index("\n}",start.start())+2] + "\n"

test = """#include <assert.h>
#include <stdint.h>
#include <stdio.h>
typedef union { float f; uint32_t u; } s1c_fb;
#define DNBOX_DIAG_S1_KIND0_Q32_RANGE 1
#define DNBOX_DIAG_S1_DIRECT_KIND0 1
"""
test += leaf(after,'blep') + leaf(after,'square_shift_blep')
test += leaf(before,'shape_kind0').replace('shape_kind0','ref')
test += leaf(after,'shape_kind0').replace('shape_kind0','opt')
test += """
static unsigned tested;
static uint32_t rng=0x9e3779b9;
static uint32_t next(void) { return rng=1664525u*rng+1013904223u; }
static void check(uint32_t phase, uint32_t d, float f) {
    float t=(float)phase*0x1p-32f, dt=((s1c_fb){.u=d}).f;
    s1c_fb a={.f=ref(f,t,dt)}, b={.f=opt(f,t,dt)};
    assert(a.u==b.u);
    tested++;
}
int main(void) {
    uint32_t anchors[]={0,0x20000000u,0x40000000u,0x80000000u,0xc0000000u,0xffffffffu};
    uint32_t ds[]={0,0x80000000u,1,0x80000001u,0x37a00000u,0x3e000000u,0x3e7fffffu,
      0x3e800000u,0x3e800001u,0x3f000000u,0xbf000000u,0x7f800000u,0xff800000u,0x7fc00000u};
    float fs[]={0,0x1p-20f,0.125f,0.12501f,0.49f,0.875f,1};
    for (unsigned i=0;i<sizeof anchors/sizeof *anchors;i++)
      for (uint32_t j=0;j<32768;j++)
        for (unsigned d=0;d<sizeof ds/sizeof *ds;d++)
          for (unsigned f=0;f<sizeof fs/sizeof *fs;f++)
            check(anchors[i]+j-16384u,ds[d],fs[f]);
    for (unsigned i=0;i<2000000;i++) {
        uint32_t phase=next(), dt=next(), fraction=next();
        check(phase,dt,(float)fraction*0x1p-32f);
    }
    printf("%u bitwise kind-0 comparisons passed\\n",tested);
}
"""
with tempfile.TemporaryDirectory() as out:
    p=Path(out)/"test.c"; p.write_text(test)
    for opt in ("-O0","-O2"):
        subprocess.run(["cc",opt,"-std=c11","-fno-fast-math","-ffp-contract=off",str(p),"-o",str(p.with_suffix(""))],check=True)
        subprocess.run([str(p.with_suffix(""))],check=True)
