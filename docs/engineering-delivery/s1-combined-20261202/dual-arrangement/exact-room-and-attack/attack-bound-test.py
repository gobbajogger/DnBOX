#!/usr/bin/env python3
"""Require the observed #657 hold to use the safe branch and never cross 0.99."""
import re
import subprocess
import sys
import tempfile
from pathlib import Path
s=Path(sys.argv[1],"firmware/src/dsp/s1c/s1c.c").read_text()
m=re.search(r"static S1_SETUP_LOCAL_INLINE int prepared_attack_stable\(const s1u_env \*env, unsigned frames\)\n#endif\n(\{.*?\n\})",s,re.S)
assert m
head=r"""
#include <stdio.h>
#include <stdint.h>
#include <assert.h>
enum {E_ATK=1,E_DEC=2};
typedef struct { float y,a; int mode; } s1u_env;
static int prepared_attack_stable(const s1u_env *env, unsigned frames)
"""
tail=r"""
static float one(s1u_env e) { volatile float p = e.a*e.y; return (1.0f-e.a)+p; }
static uint32_t state=0xcdd00017;
static uint32_t number(void) {state=state*1664525u+1013904223u;return state;}
int main(void) {
    s1u_env observed={.987747848033905f,.9999244213104248f,E_ATK};
    if (!prepared_attack_stable(&observed,256)) {
        fputs("observed #657 held filter attack is still rejected\n",stderr);return 2;
    }
    unsigned admitted=0, extra=0;
    for (unsigned i=0; i<300000; ++i) {
        unsigned n=1+number()%256u;
        /* Dense near the threshold and dense near very slow attack poles. */
        float y=0.95f+(float)(number()>>8)*(0.041f/16777216.0f);
        float a=1.0f-(float)(number()>>8)*(0.012f/16777216.0f);
        s1u_env e={y,a,E_ATK};
        if (!prepared_attack_stable(&e,n)) continue;
        ++admitted;
        if (y+(1.0f-a+0x1p-23f)*(float)n>0.9899f) ++extra;
        for (unsigned j=0;j<n;++j) {
            e.y=one(e);
            assert(e.y<=0.99f);
        }
    }
    assert(extra>1000 && admitted>1000);
    s1u_env at_edge={0.99f,.9999f,E_ATK};
    assert(!prepared_attack_stable(&at_edge,1));
    printf("300000 near-edge spans, %u admitted, %u new; no early threshold crossings\n",admitted,extra);
}
"""
with tempfile.TemporaryDirectory() as t:
    c=Path(t,"test.c"); p=Path(t,"test")
    c.write_text(head+m[1]+tail)
    subprocess.run(["cc","-std=c11","-O2","-ffp-contract=off","-DDNBOX_DIAG_S1_ATTACK_LOCAL_BOUND=1",str(c),"-o",str(p)],check=True)
    raise SystemExit(subprocess.run([str(p)]).returncode)
