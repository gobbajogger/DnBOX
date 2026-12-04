#!/usr/bin/env python3
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess, sys
f=Path(sys.argv[1]).read_text()
open_mark="/* Begin host-verified 909 hysteresis helper. */"
if open_mark in f:
    body=f.split(open_mark,1)[1].split("/* End host-verified 909 hysteresis helper. */",1)[0]
else:
    assert "bc * 16u < plan_cost(cur & act, c) * 15u" in f
    body="static inline int plan_909_improvement(uint32_t best,uint32_t cur,uint32_t bc,uint32_t cc) {return bc*16u<cc*15u;}"
test=r"""
int main(void){
#if DNBOX_DIAG_909_ONLY_HYSTERESIS
  assert(plan_909_improvement(7,6,122801,127771)); /* measured forward */
  assert(!plan_909_improvement(7,6,31000,32000)); /* equality stays sticky */
  assert(plan_909_improvement(7,6,30999,32000));
  assert(!plan_909_improvement(6,7,31001,32000));
#else
  assert(!plan_909_improvement(7,6,122801,127771));
#endif
  assert(!plan_909_improvement(10,6,122801,127771)); /* synth swap keeps stock threshold */
  assert(plan_909_improvement(11,10,113991,128391)); /* measured reverse wins either way */
  assert(!plan_909_improvement(11,10,128391,128391)); /* equal cost remains stable */
  assert(!plan_909_improvement(7,6,200,0));
}
"""
with TemporaryDirectory() as d:
    p=Path(d); (p/'test.c').write_text('#include <stdint.h>\n#include <assert.h>\n'+body+test)
    for flag in (1,0):
        subprocess.run(['cc','-std=c11','-O2',f'-DDNBOX_DIAG_909_ONLY_HYSTERESIS={flag}',str(p/'test.c'),'-o',str(p/'test')],check=True)
        subprocess.run([str(p/'test')],check=True)
print('native 909-only policy and default arithmetic verified')
