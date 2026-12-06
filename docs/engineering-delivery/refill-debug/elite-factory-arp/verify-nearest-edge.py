"""Compare the selected implementation against actual frozen intedge_quiet."""
import re,sys,subprocess,tempfile
from pathlib import Path
def extract(path):
 s=Path(path).read_text()
 return s[s.index('static inline __attribute__((always_inline)) int intedge_quiet('):s.index('static inline __attribute__((always_inline)) float morph_decoded')].strip().removesuffix('#endif').strip()
a=extract(sys.argv[1]); b=extract(sys.argv[2])
def setup(src,name):return src.replace('intedge_quiet(',name+'(')
pre=r"""
#include <stdint.h>
#include <assert.h>
#include <stdlib.h>
#include <stdio.h>
"""
test=r"""
static unsigned long checks;
static void check(uint32_t p, uint32_t step, int k, float f) {
 assert(stock(p,step,k,f)==candidate(p,step,k,f));
 checks++;
}
int main(void) {
 assert(EDGECENTERS && "nearest-edge reduction was not compiled");
 const uint32_t pivots[]={0,0x10000000,0x20000000,0x50000000,0x80000000,0x90000000,0xc0000000,0xffffffff};
 const uint32_t steps[]={0,1,1023,1024,1025,65536,0x800000,0x3ffffff,0x4000000,0xfffffff,0x10000000,0x10000001,0xffffffff};
 const float frac[]={0.f,0.75f,-0.25f, __builtin_nanf("")};
 for (int k=-1;k<5;k++) for(unsigned fi=0;fi<4;fi++)
 for(unsigned j=0;j<8;j++) for(unsigned s=0;s<13;s++)
 for(int off=-128;off<=128;off++) {
   uint32_t radius=steps[s]+1024u, p=pivots[j]+(uint32_t)off;
   check(p,steps[s],k,frac[fi]);
   check(p-radius,steps[s],k,frac[fi]);
   check(p+radius,steps[s],k,frac[fi]);
 }
 uint32_t r=0x42514abc;
 for(unsigned i=0;i<10000000;i++) {
   r=r*1664525u+1013904223u;uint32_t p=r;
   r=r*1664525u+1013904223u;uint32_t step=r&0x1fffffffu;
   check(p,step,1+(i&1),frac[(i>>1)&3]);
 }
 printf("%lu exact decisions\n",checks);
}
"""
with tempfile.TemporaryDirectory() as d:
 p=Path(d); marker="#define EDGECENTERS "+str(int('DNBOX_DIAG_S1_NEAREST_EDGE' in b))+"\n"
 (p/'test.c').write_text(pre+marker+setup(a,'stock')+setup(b,'candidate')+test)
 subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-fsanitize=undefined','-DDNBOX_DIAG_S1_NEAREST_EDGE=1',str(p/'test.c'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True)
