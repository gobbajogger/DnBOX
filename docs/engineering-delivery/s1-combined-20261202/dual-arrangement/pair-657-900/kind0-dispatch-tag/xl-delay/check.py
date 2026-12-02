from pathlib import Path
import os,re,subprocess,sys,tempfile
old,new=map(Path,sys.argv[1:3])
def get(root,file): return (root/file).read_text()
def section(s,a,b): return s[s.index(a):s.index(b,s.index(a))]
def delay(s): return section(s,'static inline __attribute__((always_inline)) float xl_read(', '#define DL_TICK')
def codec(s): return section(s,'typedef union { float f; uint32_t u; } s1u_fb;', 'uint16_t S1_SETUP_CODE(s1u_h16_put)')
b, c=delay(get(old,'s1c.c')),delay(get(new,'s1c.c'))
assert 'DNBOX_DIAG_S1_XL_H16_INLINE' in c and (new/'s1_h16_bits.h').exists(), 'opt-in shared delay codec path missing'
oldbits=codec(get(old,'s1u.c')); newbits=get(new,'s1_h16_bits.h')
code=r'''
#include <stdint.h>
#include <string.h>
#include <stdio.h>
#include <assert.h>
#define S1_SETUP_CODE(x)
#define DNBOX_DIAG_S1_XL_H16_INLINE 1
typedef struct { uint16_t *buf; unsigned len,w; float prev; } s1c_dline;
BASE_CODEC
static uint16_t s1u_h16_put(float x){return h16_encode(x);}
static float s1u_h16_get(uint16_t x){return h16_decode(x);}
NEW_CODEC
BASE_DELAY
NEW_DELAY
static uint32_t state=0xfa531934u;
static uint32_t rng(void){state^=state<<13;state^=state>>17;state^=state<<5;return state;}
static float f(uint32_t x){float v;memcpy(&v,&x,4);return v;}
static uint32_t u(float x){uint32_t v;memcpy(&v,&x,4);return v;}
int main(void) {
 const uint32_t special[]={0,0x80000000u,1,0x80000001u,0x007fffffu,0x807fffffu,0x00800000u,0x38800000u,0x387fffffu,0xb8800000u,0x477fe000u,0x47800000u,0xc7800000u,0x7f7fffffu,0xff7fffffu,0x7f800000u,0xff800000u,0x7fc01234u};
 for(unsigned i=0;i<sizeof(special)/4;++i) assert(h16_encode(f(special[i]))==s1_h16_encode(f(special[i])));
 for(unsigned i=0;i<65536;++i) assert(u(h16_decode(i))==u(s1_h16_decode(i)));
 for(unsigned i=0;i<1000000;++i){float a=f(rng());assert(h16_encode(a)==s1_h16_encode(a));}
 uint16_t a[257],b[257]; unsigned count=0;
 const unsigned lengths[]={16,17,32,63,257};
 for(unsigned j=0;j<sizeof(lengths)/sizeof(*lengths);++j) {
  unsigned n=lengths[j];
  s1c_dline x={a,n,n-1,0},y={b,n,n-1,0};
  for(unsigned i=0;i<n;++i) a[i]=b[i]=(uint16_t)rng();
  for(unsigned i=0;i<32768;++i) {
   /* zero and fractional current-cell tap after write; adjacent wrap; many
      full turns following live retime; in-range nonintegral feedback. */
   const float d[]={0.f,-0.f,.25f,1.f,1.5f,(float)n-.25f,(float)n,(float)n*73.f+.375f};
   float in=i%16<12 ? f(special[i%12]) : (float)(int32_t)rng()*0x1p-31f;
   float fb=(float)(i%127)*0x1p-7f;
   float out1=base_tick(&x,in,d[i%8],fb),out2=xl_tick(&y,in,d[i%8],fb);
   assert(u(out1)==u(out2)&&u(x.prev)==u(y.prev)&&x.w==y.w&&!memcmp(a,b,n*2));
   ++count;
  }
 }
 printf("PASS 65536 exact decode words, 1000018 encode words, %u exact delay output+complete state transitions\n",count);
}
'''.replace('BASE_CODEC',oldbits).replace('NEW_CODEC',newbits).replace('BASE_DELAY',b.replace('xl_read','base_read').replace('xl_tick','base_tick')).replace('NEW_DELAY',c)
with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as d:
 p=Path(d); (p/'check.c').write_text(code)
 for opt in ('-O0','-O2'):
  subprocess.run([os.environ.get('CC','cc'),opt,'-std=c11','-ffp-contract=off','-fno-fast-math',str(p/'check.c'),'-o',str(p/'check')],check=True)
  subprocess.run([str(p/'check')],check=True)
