#include <stdint.h>
#ifndef __PI32V2__
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#endif
#define Q32 4294967296.0
#define S1_GENERIC_CODE(x)
#define DNBOX_DIAG_S1_EDGEFREE 1
#define DNBOX_DIAG_S1_DROP_FP_EDGEFREE 1
#define DNBOX_DIAG_S1_INTEDGE 1
#define DNBOX_DIAG_S1_BLEP_KIND0 1
#define DNBOX_DIAG_S1_DIRECT_KIND0 1
#define DNBOX_DIAG_S1_KIND0_TAG 1
#define DNBOX_DIAG_S1_TAG33_PLAIN 1
#define DNBOX_DIAG_S1_KIND0_Q32_RANGE 1
typedef union {float f;uint32_t u;} s1c_fb;
#include "stock.inc"
#ifndef __PI32V2__
int admits(int,uint32_t,uint32_t,unsigned,int);
static uint32_t r=0x88ee656;
static uint32_t rnd(void){ r=1664525*r+1013904223;return r;}
int main(void) {
  uint32_t checked[3]={0}, accepted[3]={0};
  const int tags[]={3,5,7};
  for(int scenario=0;scenario<3;++scenario)
  for(unsigned i=0;i<210000;++i){
    int tag=tags[scenario];
    unsigned n=1+(i%8);
    uint32_t p=rnd();
    float dt=(float)(rnd()>>4)*0x1p-32f;
    uint32_t step=dt*0x1p32f;
    float f=(i%11==0 && tag!=7) ? 0.0f : (float)(rnd()>>8)*0x1p-24f;
    if(tag==7 && f==0.0f) f=1.0f;
    if(i%17==0) f=1.0f;
    if(i%11==1) p=(1u<<(i%2?29:31)) + (uint32_t)((int)(rnd()%4096)-2048);
    if(!admits(tag,p,step,n,f>0.0f)) continue;
    ++accepted[scenario];
    uint32_t q=p;
    for(unsigned j=0;j<n;++j){
      float ref=morph_decoded(&p,dt,tag,f,1,step,1);
      float out=shape_morph_plain(tag==7?0:tag>>1,f,(float)q*0x1p-32f);
      q+=step;
      if(memcmp(&ref,&out,4)||p!=q){fprintf(stderr,"mismatch %d %08x\n",tag,q);return 1;}
      ++checked[scenario];
    }
  }
  printf("tag3 %u spans/%u samples, tag5 %u/%u, tag7 %u/%u exact\n",accepted[0],checked[0],accepted[1],checked[1],accepted[2],checked[2]);
}
#endif
