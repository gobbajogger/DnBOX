import sys,pathlib
a,b=[pathlib.Path(x).read_text() for x in sys.argv[1:3]]
head=r'''
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "s1_h16_bits.h"
#define S1C_EXT 1
#define S1C_DL_H16 1
#define DNBOX_DIAG_S1_XL_H16_INLINE 1
#define DNBOX_DIAG_S1_DELAY_ON_TICK 1
#define DNBOX_DIAG_S1_XL_UNIT_STRIDE 1
#define S1C_LIVE_DELAY 1
#define S1C_OPT_A 1
#define S1C_DLN 5
#define S1C_DLMONO 1
#define S1_SETUP_CODE(x)
typedef struct {int16_t *buf; int w,len; float prev;} s1c_dline;
typedef struct {s1c_dline dl[4]; int ddec,dmono,dk; float da[2],d0[2],d1[2],sr,DLT,DLFB;} synth;
typedef float (*fn)(s1c_dline*,float,float,float);
static unsigned resolutions[2], mode, ncalls[2];
static s1c_dline *base[2];
static unsigned rows[2][3];
static fn resolve(fn f) { ++resolutions[mode]; return f; }
#define S1_SETUP_ENTRY(f) resolve(f)
#define P(x) (s->x)
#define fm_mac_add(a,b,c) ((a)+(b)*(c))
'''
start=a.index('static inline __attribute__((always_inline)) float xl_read')
end=a.index('#elif S1C_EXT',start)
print(head+a[start:end].replace('    float o = xl_read(d, del);','    rows[mode][ncalls[mode]++] = d-base[mode];\n    float o = xl_read(d, del);'))
for name,src,flag in [('before',a,0),('after',b,int(sys.argv[3]))]:
    i=src.index('        int dd = s->ddec;',src.index('if (s->dly_dirty && n)'))
    j=src.index('        float dm = P(DLMIX)',i)
    print(f'#undef DNBOX_DIAG_S1_XL_CALL_ONCE\n#define DNBOX_DIAG_S1_XL_CALL_ONCE {flag}\nstatic void {name}(synth *s,float dL,float dR,float *out){{\n'+src[i:j]+'\nout[0]=oL;out[1]=oRR;\n}')
print(r'''
int main(void){
 unsigned tested=0;
 for(int dd=1;dd<=12;++dd) for(int mono=0;mono<2;++mono){
   int16_t ring[2][4][64]={0};
   synth s[2]={0};
   for(mode=0;mode<2;++mode){
      s[mode].ddec=dd; s[mode].dmono=mono; s[mode].sr=44100;
      base[mode]=s[mode].dl;
      for(int j=0;j<4;++j){s[mode].dl[j].buf=ring[mode][j];s[mode].dl[j].len=16*(1+j);}
   }
   for(int i=0;i<8192;++i){
      float out[2][2];
      float l=(float)((i*98761)%5897-2948)/8192, r=(float)((i*5939)%3457-1728)/4096;
      if(i%53==0) l=-0.0f;
      for(mode=0;mode<2;++mode){s[mode].DLT=(float)(16+(i*277)%18545)/44100; s[mode].DLFB=(float)((i*1631)%1201)/1000; resolutions[mode]=ncalls[mode]=0;}
      mode=0;before(&s[0],l,r,out[0]);mode=1;after(&s[1],l,r,out[1]);
      assert(!memcmp(out[0],out[1],sizeof out[0]) && !memcmp(ring[0],ring[1],sizeof ring[0]));
      for(int j=0;j<4;++j){assert(s[0].dl[j].w==s[1].dl[j].w); assert(!memcmp(&s[0].dl[j].prev,&s[1].dl[j].prev,sizeof(float)));}
      assert(s[0].dk==s[1].dk && !memcmp(s[0].da,s[1].da,sizeof s[0].da) && !memcmp(s[0].d0,s[1].d0,sizeof s[0].d0) && !memcmp(s[0].d1,s[1].d1,sizeof s[0].d1));
      assert(ncalls[0]==ncalls[1] && !memcmp(rows[0],rows[1],ncalls[0]*sizeof(unsigned)));
      assert(resolutions[0]==ncalls[0]);
      assert(resolutions[1]==(DNBOX_DIAG_S1_XL_CALL_ONCE ? (ncalls[1]!=0) : ncalls[1]));
      ++tested;
   }
 }
 printf("%u exact PCM/ring/filter state+line-order transitions; entry resolutions per active tick %s\n",tested,DNBOX_DIAG_S1_XL_CALL_ONCE?"one":"baseline");
}
''')
