"""Run unchanged 808 pulse shaper against the actual candidate function."""
import re,subprocess,sys,tempfile
from pathlib import Path
here=Path(__file__).resolve().parent
ref=(here/'drum808-original.c').read_text()
new=(here/'source/firmware/src/dsp/drum808.c').read_text()
if 'DNBOX_DIAG_D8_SHAPER_EXACT' not in new: sys.exit('FAIL: missing exact shaper shortcut')
def fn(src,name):
 return re.search(r'(\bfloat '+name+r'\([^\n]+\)\n\{[^\n]*(?:\n(?!\}).*)*\n\})',src)[1]
src=r'''
#include <assert.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#define SH_A 7.140810433e-01f
#define SH_DC 4.489016237e-02f
#define fm_expf expf
#define fm_fabsf fabsf
static float fm_mac_add(float a,float b,float c){return a+b*c;}
static uint32_t bits(float x){uint32_t u;memcpy(&u,&x,4);return u;}
static float word(uint32_t u){float x;memcpy(&x,&u,4);return x;}
'''+'\n'+fn(ref,'d8_expm1')+'\n'+fn(ref,'shaper').replace('shaper(','original(')+'\n'+fn(new,'shaper')+r'''
static void check(float a,float b,float g) {
  float y=original(&a,g), z=shaper(&b,g);
  assert(bits(y)==bits(z)&&bits(a)==bits(b));
}
int main(void) {
 for(uint32_t i=0x32000000;i<=0x33800000;i++){
   float v=word(i|0x80000000u);
   assert(bits(d8_expm1(v))==bits(v));
 }
 for(unsigned i=0;i<=5120;i++){
  float a=0.0f,b=-0.0f;
  for(unsigned s=0;s<512;s++){
   const float g=s<17?(float)i/4096.0f:0.0f;
   float y=original(&a,g),z=shaper(&b,g);
   assert(bits(y)==bits(z)&&bits(a)==bits(b));
  }
 }
 for(unsigned s=0;s<4;s++)for(unsigned g=0;g<2;g++)check(word((s&1)<<31),word((s&1)<<31),word(g<<31));
 puts("PASS: 25,165,825 binary32 exponential inputs and 2,621,952 shaper frames; matching output and state");
}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'t.c';p.write_text(src)
 for opt in ('-O0','-O2'):
  subprocess.run(['cc',opt,'-std=c11','-fno-fast-math','-ffp-contract=off','-DDNBOX_DIAG_D8_SHAPER_EXACT=1',p,'-o',Path(d)/'t','-lm'],check=True)
  subprocess.run([Path(d)/'t'],check=True)
