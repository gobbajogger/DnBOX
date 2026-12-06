#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define S1_GENERIC_CODE(x)
typedef union { float f; uint32_t u; } s1c_fb;
#include "osc-body-int.inc"
#define Q32 4294967296.0f
#include "int-edge.inc"
extern unsigned s1c_intedge_ticks;
static unsigned trials;
static uint32_t step(float dt) {return (uint32_t)(int32_t)(dt*2147483520.0f)<<1;}
static void test(uint32_t ph,float dt,float f) {
 for(int k=0;k<3;k++){
  const float t=(float)ph*0x1p-32f, want=k==0?shape_kind0(f,t,dt,0):shape_morph(k,f,t,dt);
  uint32_t q=ph;
  const float got=morph_decoded(&q,dt,k,f,1,step(dt));
  if(memcmp(&want,&got,4) || q!=ph+step(dt)){fprintf(stderr,"%d %08x %a %a: %a %a\n",k,ph,dt,f,want,got);exit(1);}
  ++trials;
 }
}
int main(void){
 uint32_t x=0x9e3779b9;
 for(unsigned i=0;i<800000;i++){
  x=x*1664525u+1013904223u;
  const float dt=(float)x*(i%9==0?0x1p-33f:0x1p-36f);
  x=x*1664525u+1013904223u; uint32_t ph=x;
  const float f=i%13==0?1:i%17==0?0:(float)(x&0x7fffffffu)*0x1p-31f;
  test(ph,dt,f);
  const uint32_t e = i%3==0?0u:i%3==1?0x20000000u:0x80000000u;
  const uint32_t d=step(dt);
  test(e+d+(i%2049)-1024u,dt,f);
  test(e-d+(i%2049)-1024u,dt,f);
 }
 if(!s1c_intedge_ticks || s1c_intedge_ticks>=trials)return 2;
 printf("%u exact comparisons; %u integer-edge admissions\n",trials,s1c_intedge_ticks);
}
